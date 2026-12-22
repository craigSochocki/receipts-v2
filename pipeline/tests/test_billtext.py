"""Bill texts from GovInfo: fetching a Congress's BILLS zips and reading each printing."""

import io
import urllib.parse
import zipfile
from datetime import date

import pytest

from bills import govinfo_texts
from bills.billtext import AmendmentPrinting, BillText, latest_per_bill, read_bill_text
from bills.keys import TYPES, BillKey
from fec.fetch_raw import fetch_govinfo_bill_texts


# Placeholder printings shaped like GovInfo's BILLS files; not real bills.
def bill_xml(number: int, stage: str, words: str, bill_type: str = "bill") -> bytes:
    return f"""<bill legis-stage="{stage}" legis-type="{bill_type}" stage-count="1">
    <form><legis-num>X. {number}</legis-num></form>
    <legis-body><section><header>1. A placeholder change.</header>
    <text>{words}</text></section></legis-body></bill>""".encode()


RESOLUTION_XML = b"""<resolution resolution-stage="Introduced-in-House" resolution-type="house-joint" stage-count="1">
<form><legis-num>H. J. RES. 7</legis-num></form>
<resolution-body><preamble><enumerated>Whereas a placeholder emergency was declared;</enumerated></preamble>
<section section-type="undesignated-section"><text>That the placeholder emergency is terminated.</text></section>
</resolution-body></resolution>"""


def test_a_printing_reads_its_key_version_and_words():
    text = read_bill_text("BILLS-119hr72ih.xml", bill_xml(72, "Introduced-in-House", "A placeholder thing is done."), 1)
    assert text.key == BillKey(119, "hr", 72)
    assert (text.version, text.stage, text.text) == (
        "ih",
        "Introduced-in-House",
        "1. A placeholder change. A placeholder thing is done.",
    )


def test_a_resolution_reads_its_preamble_then_its_section():
    text = read_bill_text("BILLS-119hjres7ih.xml", RESOLUTION_XML, 1)
    assert text.key == BillKey(119, "hjres", 7)
    assert text.text == (
        "Whereas a placeholder emergency was declared;\n\nThat the placeholder emergency is terminated."
    )


def test_a_file_with_no_body_or_a_name_that_isnt_a_printing_stops_the_read():
    with pytest.raises(ValueError, match="no bill body"):
        read_bill_text("BILLS-119hr72ih.xml", b"<bill/>", 1)
    with pytest.raises(ValueError, match="file name"):
        read_bill_text("BILLSTATUS-119hr72.xml", bill_xml(72, "Introduced-in-House", "Words."), 1)


AMENDMENT_XML = b"""<amendment-doc amend-type="engrossed-amendment" amend-degree="first">
<engrossed-amendment-body><section><text>Strike all after the enacting clause.</text></section>
</engrossed-amendment-body></amendment-doc>"""


def test_an_amendment_printing_is_refused_as_its_own_kind_of_file():
    with pytest.raises(AmendmentPrinting):
        read_bill_text("BILLS-119hr1eas.xml", AMENDMENT_XML, 1)


def test_a_second_printing_of_a_stage_reads_under_its_suffixed_name():
    text = read_bill_text("BILLS-119hr3426rfs2.xml", bill_xml(3426, "Referred-to-Senate", "Words."), 1)
    assert (text.key, text.version) == (BillKey(119, "hr", 3426), "rfs2")


def test_a_printing_that_names_no_stage_ranks_by_its_version_code():
    def unstaged(version: str) -> BillText:
        xml = bill_xml(1, "Introduced-in-House", "Words.").replace(b'legis-stage="Introduced-in-House" ', b"")
        return read_bill_text(f"BILLS-119hr1{version}.xml", xml, 1)

    introduced, engrossed, enrolled = unstaged("ih"), unstaged("eh"), unstaged("enr")
    assert introduced.stage == ""
    assert latest_per_bill([introduced, engrossed, enrolled])[BillKey(119, "hr", 1)] is enrolled
    assert latest_per_bill([introduced, engrossed])[BillKey(119, "hr", 1)] is engrossed


def test_the_newest_stage_is_a_bills_text_on_the_title_ladder():
    def printing(version, stage, session=1, count=1, words="Words."):
        xml = bill_xml(5, stage, words).replace(b'stage-count="1"', f'stage-count="{count}"'.encode())
        return read_bill_text(f"BILLS-119hr5{version}.xml", xml, session)

    introduced = printing("ih", "Introduced-in-House")
    reported = printing("rh", "Reported-in-House")
    engrossed = printing("eh", "Engrossed-in-House")
    enrolled = printing("enr", "Enrolled")
    assert latest_per_bill([introduced, reported])[BillKey(119, "hr", 5)] is reported
    assert latest_per_bill([reported, engrossed])[BillKey(119, "hr", 5)] is engrossed
    assert latest_per_bill([engrossed, enrolled])[BillKey(119, "hr", 5)] is enrolled
    # A tie goes to the higher stage count, then the later session.
    recounted = printing("rh", "Reported-in-House", count=2)
    next_session = printing("rh", "Reported-in-House", session=2)
    assert latest_per_bill([reported, recounted])[BillKey(119, "hr", 5)] is recounted
    assert latest_per_bill([reported, next_session])[BillKey(119, "hr", 5)] is next_session


class FakeTexts:
    """Serves each session and bill type's zip with one placeholder printing in it."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.agents: set[str | None] = set()

    def urlopen(self, request, timeout=None):
        self.asked.append(request.full_url)
        self.agents.add(request.get_header("User-agent"))
        parts = urllib.parse.urlsplit(request.full_url).path.split("/")
        bill_type = parts[-2]
        body = io.BytesIO()
        with zipfile.ZipFile(body, "w") as archive:
            archive.writestr(
                f"BILLS-119{bill_type}1ih.xml",
                bill_xml(1, "Introduced-in-House", "A placeholder thing is done.", bill_type),
            )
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
    fake = FakeTexts()
    monkeypatch.setattr("urllib.request.urlopen", fake.urlopen)
    monkeypatch.setattr("time.sleep", lambda _: None)
    return fake


def test_each_begun_sessions_zip_for_each_type_is_saved_and_unpacked(bulk, tmp_path):
    saved = govinfo_texts.fetch_congress(119, tmp_path / "119", date(2026, 12, 8))
    assert [url for url, _ in saved] == [
        govinfo_texts.zip_url(119, session, bill_type)
        for session in (1, 2)
        for bill_type in TYPES
    ]
    assert (tmp_path / "119/2/hjres/BILLS-119hjres1ih.xml").exists()
    assert bulk.agents == {govinfo_texts.USER_AGENT}


def test_the_fetch_saves_the_sitting_congress_under_the_cycle(bulk, tmp_path):
    raw_files = fetch_govinfo_bill_texts(2026, tmp_path, date(2026, 12, 8))
    assert raw_files[0].path == "2026/govinfo_bill_texts/119/1/hr.zip"
    assert {raw_file.rows for raw_file in raw_files} == {1}
    assert len(raw_files) == 2 * len(TYPES)


def test_saved_texts_are_read_with_their_address_on_govinfo(bulk, tmp_path):
    fetch_govinfo_bill_texts(2026, tmp_path, date(2026, 12, 8))
    saved = govinfo_texts.read_saved(tmp_path)
    assert len(saved) == 2 * len(TYPES)
    session, name, xml, url = saved[0]
    assert (session, name) == (1, "BILLS-119hconres1ih.xml")
    assert url == govinfo_texts.file_url(119, 1, "hconres", name)
    assert read_bill_text(name, xml, session).key.bill_type == "hconres"


def test_a_file_the_reader_cant_read_stops_the_fetch_by_name(bulk, tmp_path, monkeypatch):
    monkeypatch.setattr(
        govinfo_texts, "read_bill_text", lambda name, xml, session: read_bill_text(name, b"<bill/>", session)
    )
    with pytest.raises(ValueError, match="BILLS-119hr1ih.xml"):
        govinfo_texts.fetch_congress(119, tmp_path / "119", date(2026, 12, 8))


def test_fetch_raw_dispatches_the_new_key(monkeypatch, tmp_path):
    from fec import fetch_raw

    called = {}
    monkeypatch.setattr(
        fetch_raw, "fetch_govinfo_bill_texts", lambda *args: called.setdefault("args", args) or []
    )
    fetch_raw.fetch_key(govinfo_texts.KEY, 2026, tmp_path)
    assert called["args"][0] == 2026
