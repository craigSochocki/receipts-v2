"""Bills from GovInfo: fetching a Congress's Bill Status zips and reading each bill."""

import io
import urllib.error
import urllib.parse
import zipfile
from datetime import date
from email.message import Message

import pytest

from bills import govinfo
from bills.billstatus import read_billstatus, read_billstatus_amendments
from bills.keys import TYPES, BillKey
from fec.fetch_raw import fetch_govinfo_bills

# Placeholder records shaped like GovInfo's Bill Status files; not real bills.
SUMMARY_HTML = (
    "<p><strong>Placeholder Act of 2026</strong></p> <p>This bill requires the U.S. Postal Service to"
    " do a placeholder thing. It also does another.</p> <p>Second paragraph.</p>"
)


def summary_xml(version: str, action_date: str, html: str) -> str:
    return (
        f"<summary><versionCode>{version}</versionCode><actionDate>{action_date}</actionDate>"
        f"<updateDate>{action_date}T00:00:00Z</updateDate><text><![CDATA[{html}]]></text></summary>"
    )


def bill_xml(number: int = 1, summaries: str = "", titles: str = "", bill_type: str = "HR", amendments: str = "") -> bytes:
    return f"""<billStatus><bill>
        <number>{number}</number><type>{bill_type}</type><congress>119</congress>
        <updateDate>2026-01-01T00:00:00Z</updateDate><introducedDate>2026-01-02</introducedDate>
        <title>Placeholder Act {number}</title><titles>{titles}</titles><summaries>{summaries}</summaries>{amendments}
        <sponsors><item><bioguideId>X000001</bioguideId></item></sponsors>
        <cosponsors><item><bioguideId>X000002</bioguideId></item><item><bioguideId>X000003</bioguideId>
        <sponsorshipWithdrawnDate>2026-01-04</sponsorshipWithdrawnDate></item></cosponsors>
        <policyArea><name>Placeholder Policy</name></policyArea>
        <latestAction><actionDate>2026-02-03</actionDate><text>Passed House.</text></latestAction>
    </bill></billStatus>""".encode()


# The layout GovInfo's user guide describes, with older element names.
GUIDE_LAYOUT = b"""<billStatus><bill>
    <billNumber>7</billNumber><billType>HJRES</billType><congress>119</congress>
    <updateDate>2026-01-01T00:00:00Z</updateDate><title/>
    <titles><item><titleType>Display Title</titleType><title>Placeholder Resolution</title></item></titles>
    <summaries><billSummaries><item><versionCode>00</versionCode><actionDate>2026-01-02</actionDate>
        <text><![CDATA[<p>This joint resolution does a placeholder thing.</p>]]></text></item></billSummaries></summaries>
    <sponsors><item><identifiers><bioguideId>X000001</bioguideId></identifiers></item></sponsors>
    <primarySubject><name>Placeholder Policy</name></primarySubject>
    <lastAction><actionDate>2026-02-03</actionDate><text>Became law.</text></lastAction>
</bill></billStatus>"""


class FakeGovInfo:
    """Serves each bill type's zip with one placeholder bill in it; records what it was asked for."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.agents: set[str | None] = set()
        self.broken_zips: set[str] = set()  # bill types whose zip answers 500

    def urlopen(self, request, timeout=None):
        self.asked.append(request.full_url)
        self.agents.add(request.get_header("User-agent"))
        name = urllib.parse.urlsplit(request.full_url).path.split("/")[-1]
        bill_type = urllib.parse.urlsplit(request.full_url).path.split("/")[-2]
        if name.endswith(".xml"):
            number = int(name.removeprefix(f"BILLSTATUS-119{bill_type}").removesuffix(".xml"))
            return FakeResponse(bill_xml(number, bill_type=bill_type.upper()))
        if bill_type in self.broken_zips:
            raise urllib.error.HTTPError(request.full_url, 500, "Internal Server Error", Message(), None)
        body = io.BytesIO()
        with zipfile.ZipFile(body, "w") as archive:
            archive.writestr(f"BILLSTATUS-119{bill_type}1.xml", bill_xml(1, bill_type=bill_type.upper()))
        return FakeResponse(body.getvalue())


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def read(self) -> bytes:
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture
def bulk(monkeypatch):
    fake = FakeGovInfo()
    monkeypatch.setattr("urllib.request.urlopen", fake.urlopen)
    monkeypatch.setattr("time.sleep", lambda _: None)
    return fake


def test_a_bill_reads_its_summarys_first_sentence_past_the_bold_name():
    titles = (
        "<item><titleType>Short Titles as Introduced</titleType><title>Introduced Name Act</title></item>"
        "<item><titleType>Short Titles as Enacted</titleType><title>Enacted Name Act</title></item>"
    )
    bill = read_billstatus(bill_xml(summaries=summary_xml("00", "2026-01-02", SUMMARY_HTML), titles=titles))
    assert bill.key == BillKey(119, "hr", 1)
    assert bill.summary_first_sentence == "This bill requires the U.S. Postal Service to do a placeholder thing."
    assert bill.summary_text is not None and bill.summary_text.startswith("Placeholder Act of 2026\n\nThis bill")
    assert bill.short_title == "Enacted Name Act"
    assert (bill.summary_as_of, bill.sponsor_bioguide_id, bill.policy_area) == (date(2026, 1, 2), "X000001", "Placeholder Policy")
    assert (bill.latest_action_on, bill.latest_action) == (date(2026, 2, 3), "Passed House.")


def test_a_withdrawn_cosponsor_is_not_counted():
    assert read_billstatus(bill_xml()).cosponsor_count == 1


def test_a_bill_with_no_summary_reads_none_so_the_card_says_no_summary_yet():
    bill = read_billstatus(bill_xml())
    assert (bill.summary_text, bill.summary_first_sentence, bill.short_title) == (None, None, None)


def test_the_newest_summary_is_the_one_read():
    summaries = summary_xml("36", "2026-05-01", "<p>New one.</p>") + summary_xml("00", "2025-01-01", "<p>Old one.</p>")
    bill = read_billstatus(bill_xml(summaries=summaries))
    assert (bill.summary_first_sentence, bill.summary_version) == ("New one.", "36")


def test_a_file_in_the_user_guides_layout_reads_the_same_details():
    bill = read_billstatus(GUIDE_LAYOUT)
    assert (bill.key, bill.title, bill.policy_area) == (BillKey(119, "hjres", 7), "Placeholder Resolution", "Placeholder Policy")
    assert (bill.summary_first_sentence, bill.sponsor_bioguide_id) == ("This joint resolution does a placeholder thing.", "X000001")
    assert (bill.latest_action_on, bill.latest_action) == (date(2026, 2, 3), "Became law.")


def test_a_file_with_no_bill_stops_the_read():
    with pytest.raises(ValueError, match="no bill"):
        read_billstatus(b"<billStatus/>")


HOUSE_AMENDMENT = """
    <amendments><item>
        <number>25</number><type>HAMDT</type>
        <description>An amendment to do a placeholder thing in the bill.</description>
        <actions><item><actionDate>2026-02-03</actionDate><text>On agreeing to the amendment Agreed to.</text>
        <recordedVotes><recordedVote><rollNumber>3</rollNumber><chamber>House</chamber>
        <congress>119</congress><sessionNumber>2</sessionNumber></recordedVote></recordedVotes>
        </item></actions>
    </item></amendments>
"""

SENATE_AMENDMENT = """
    <amendments><item>
        <number>9998</number><type>SAMDT</type>
        <purpose>To make a placeholder change to the placeholder program.</purpose>
        <actions><item><actionDate>2026-02-03</actionDate><text>Amendment agreed to.</text>
        <recordedVotes><recordedVote><rollNumber>3</rollNumber><chamber>Senate</chamber>
        <congress>119</congress><sessionNumber>2</sessionNumber></recordedVote></recordedVotes>
        </item></actions>
    </item></amendments>
"""


def test_amendment_items_read_their_description_purpose_and_recorded_votes():
    key, items = read_billstatus_amendments(bill_xml(amendments=HOUSE_AMENDMENT))
    assert key == BillKey(119, "hr", 1)
    assert items == [
        {
            "number": "25",
            "type": "HAMDT",
            "description": "An amendment to do a placeholder thing in the bill.",
            "purpose": None,
            "votes": [{"chamber": "House", "session": 2, "roll_number": 3}],
        }
    ]

    key, items = read_billstatus_amendments(bill_xml(bill_type="S", amendments=SENATE_AMENDMENT))
    assert key == BillKey(119, "s", 1)
    assert items[0]["purpose"] == "To make a placeholder change to the placeholder program."
    assert items[0]["description"] is None
    assert items[0]["votes"] == [{"chamber": "Senate", "session": 2, "roll_number": 3}]


def test_a_bill_with_no_amendments_element_reads_no_items():
    assert read_billstatus_amendments(bill_xml()) == (BillKey(119, "hr", 1), [])


def test_each_bill_types_zip_is_saved_and_unpacked(bulk, tmp_path):
    saved = govinfo.fetch_congress(119, tmp_path / "119", set())
    assert [url for url, _ in saved] == [govinfo.zip_url(119, bill_type) for bill_type in TYPES]
    assert (tmp_path / "119/hjres/BILLSTATUS-119hjres1.xml").exists()
    assert bulk.agents == {govinfo.USER_AGENT}


def test_the_fetch_saves_the_sitting_congress_under_the_cycle(bulk, tmp_path):
    raw_files = fetch_govinfo_bills(2026, tmp_path, date(2026, 12, 8))
    assert [raw_file.path for raw_file in raw_files][:2] == ["2026/govinfo_bills/119/hr.zip", "2026/govinfo_bills/119/s.zip"]
    assert {raw_file.rows for raw_file in raw_files} == {1}


def test_saved_bills_are_read_with_their_address_on_govinfo(bulk, tmp_path):
    fetch_govinfo_bills(2026, tmp_path, date(2026, 12, 8))
    saved = govinfo.read_saved(tmp_path)
    assert len(saved) == len(TYPES)
    assert {url for _, url in saved} == {govinfo.file_url(BillKey(119, bill_type, 1)) for bill_type in TYPES}
    assert {read_billstatus(xml).key.bill_type for xml, _ in saved} == set(TYPES)


def test_a_file_the_reader_cant_read_stops_the_fetch_by_name(bulk, tmp_path, monkeypatch):
    monkeypatch.setattr(govinfo, "read_billstatus", lambda xml: read_billstatus(b"<billStatus/>"))
    with pytest.raises(ValueError, match="BILLSTATUS-119hr1.xml"):
        govinfo.fetch_congress(119, tmp_path / "119", set())


def test_a_zip_govinfo_wont_serve_is_made_from_the_voted_bills_files(bulk, tmp_path):
    bulk.broken_zips.add("hr")
    voted = {BillKey(119, "hr", 5), BillKey(119, "hr", 9), BillKey(119, "s", 2)}
    saved = dict(govinfo.fetch_congress(119, tmp_path / "119", voted))
    assert sorted(path.name for path in (tmp_path / "119/hr").glob("*.xml")) == [
        "BILLSTATUS-119hr5.xml",
        "BILLSTATUS-119hr9.xml",
    ]
    assert tmp_path / "119/hr.zip" in saved.values()
    assert govinfo.file_url(BillKey(119, "s", 2)) not in bulk.asked


def test_a_refused_zip_is_not_tried_file_by_file(bulk, tmp_path, monkeypatch):
    def refuse(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 404 if "zip" not in request.full_url else 403, "No", Message(), None)

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(urllib.error.HTTPError):
        govinfo.fetch_congress(119, tmp_path / "119", {BillKey(119, "hr", 5)})
