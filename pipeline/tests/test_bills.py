"""Bills from Congress.gov: which bill a roll call was on, fetching each voted bill, and reading it."""

import io
import json
import urllib.error
import urllib.parse
from datetime import date

import pytest

from bills import congressgov
from bills.keys import BillKey, of_house_roll_call, of_senate_roll_call
from bills.read import congressgov_url, read_bill, short_title
from fec.fetch_raw import fetch_bills
from votes import house

# Placeholder records shaped like Congress.gov's API answers; not real bills.
SUMMARY_HTML = (
    "<p><strong>Placeholder Act of 2026</strong></p> <p>This bill requires the U.S. Postal Service to"
    " do a placeholder thing. It also does another.</p> <p>Second paragraph.</p>"
)


def bill_record(number: int, update: str = "2026-01-01") -> dict:
    return {
        "congress": 119, "type": "HR", "number": str(number), "title": f"Placeholder Act {number}",
        "updateDate": update, "introducedDate": "2026-01-02",
        "sponsors": [{"bioguideId": "X000001"}], "cosponsors": {"count": 3},
        "policyArea": {"name": "Placeholder Policy"},
        "latestAction": {"actionDate": "2026-02-03", "text": "Passed House."},
    }


def listed(number: int, update: str = "2026-01-01") -> dict:
    return {"congress": 119, "type": "HR", "number": str(number), "updateDate": update}


class FakeCongressGov:
    """Serves a list of bills 1 to 3 and each bill's record; counts what it was asked for."""

    def __init__(self) -> None:
        self.updates = {1: "2026-01-01", 2: "2026-01-01", 3: "2026-01-01"}
        self.asked: list[str] = []
        self.keys: set[str | None] = set()
        self.agents: set[str | None] = set()

    def urlopen(self, request, timeout=None):
        url = urllib.parse.urlsplit(request.full_url)
        self.asked.append(url.path)
        self.keys.add(request.get_header("X-api-key"))
        self.agents.add(request.get_header("User-agent"))
        assert "api_key" not in url.query
        query = urllib.parse.parse_qs(url.query)
        parts = url.path.removeprefix("/v3/bill/").split("/")
        if len(parts) == 1:
            bills = [listed(number, update) for number, update in self.updates.items()]
            offset, limit = int(query["offset"][0]), int(query["limit"][0])
            body = {"bills": bills[offset : offset + limit], "pagination": {"count": len(bills)}}
        elif len(parts) == 3:
            body = {"bill": bill_record(int(parts[2]), self.updates[int(parts[2])])}
        elif parts[3] == "summaries":
            body = {"summaries": [{"versionCode": "00", "actionDate": "2026-01-02", "text": SUMMARY_HTML}]}
        else:
            body = {"titles": [{"titleType": "Short Titles as Introduced", "title": f"Placeholder Act {parts[2]}"}]}
        return FakeResponse(json.dumps(body).encode())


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
def api(monkeypatch):
    fake = FakeCongressGov()
    monkeypatch.setattr("urllib.request.urlopen", fake.urlopen)
    monkeypatch.setattr(congressgov, "PAUSE", 0)
    monkeypatch.setattr(congressgov, "PAGE", 2)
    return fake


def house_roll_call(legis_num: str | None) -> house.RollCall:
    return house.RollCall(
        congress=119, session=1, roll_number=1, vote_date=date(2025, 1, 3), question="On Passage",
        vote_type="YEA-AND-NAY", result="Passed", legis_num=legis_num, description=None,
        amendment_number=None, amendment_author=None,
        yea_total=None, nay_total=None, present_total=None, not_voting_total=None, positions=(),
    )


@pytest.mark.parametrize(
    ("legis_num", "key"),
    [
        ("H R 6644", BillKey(119, "hr", 6644)),
        ("H J RES 7", BillKey(119, "hjres", 7)),
        ("S CON RES 12", BillKey(119, "sconres", 12)),
        ("H RES 5", BillKey(119, "hres", 5)),
        ("QUORUM", None),
        (None, None),
    ],
)
def test_a_house_roll_call_names_its_bill_as_the_clerk_prints_it(legis_num, key):
    assert of_house_roll_call(house_roll_call(legis_num)) == key


def test_a_senate_roll_call_names_its_bill_and_a_nomination_none():
    from test_votes_senate import read

    assert of_senate_roll_call(read(1)) == BillKey(119, "s", 9999)
    assert of_senate_roll_call(read(2)) is None


def test_a_bill_reads_its_summarys_first_sentence_past_the_bold_name():
    bill = read_bill(BillKey(119, "hr", 1), {
        "bill": bill_record(1),
        "summaries": [{"versionCode": "00", "actionDate": "2026-01-02", "text": SUMMARY_HTML}],
        "titles": [
            {"titleType": "Short Titles as Introduced", "title": "Introduced Name Act"},
            {"titleType": "Short Titles as Enacted", "title": "Enacted Name Act"},
        ],
    })
    assert bill.summary_first_sentence == "This bill requires the U.S. Postal Service to do a placeholder thing."
    assert bill.summary_text is not None and bill.summary_text.startswith("Placeholder Act of 2026\n\nThis bill")
    assert bill.short_title == "Enacted Name Act"
    assert (bill.summary_as_of, bill.sponsor_bioguide_id, bill.cosponsor_count) == (date(2026, 1, 2), "X000001", 3)


def test_a_bill_with_no_summary_reads_none_so_the_card_says_no_summary_yet():
    bill = read_bill(BillKey(119, "hr", 1), {"bill": bill_record(1), "summaries": [], "titles": []})
    assert (bill.summary_text, bill.summary_first_sentence, bill.short_title) == (None, None, None)


def test_the_newest_summary_is_the_one_read():
    older = {"versionCode": "00", "actionDate": "2025-01-01", "text": "<p>Old one.</p>"}
    newer = {"versionCode": "36", "actionDate": "2026-05-01", "text": "<p>New one.</p>"}
    bill = read_bill(BillKey(119, "hr", 1), {"bill": bill_record(1), "summaries": [newer, older], "titles": []})
    assert (bill.summary_first_sentence, bill.summary_version) == ("New one.", "36")


def test_a_bills_page_is_its_congressgov_address():
    assert congressgov_url(BillKey(119, "hjres", 7)) == "https://www.congress.gov/bill/119th-congress/house-joint-resolution/7"
    assert congressgov_url(BillKey(111, "s", 1)) == "https://www.congress.gov/bill/111th-congress/senate-bill/1"


def test_each_voted_bill_is_saved_with_its_list_entry_and_packed(tmp_path, api):
    archive = congressgov.fetch_congress(119, {BillKey(119, "hr", 1), BillKey(119, "hr", 3)}, tmp_path / "119", "KEY")
    saved = json.loads((tmp_path / "119/hr1.json").read_text())
    assert saved["listed"] == listed(1)
    assert saved["summaries"][0]["versionCode"] == "00"
    assert not (tmp_path / "119/hr2.json").exists()
    assert archive == tmp_path / "119.zip"
    assert api.keys == {"KEY"}


def test_an_unchanged_bill_is_not_asked_for_again_and_a_changed_one_is(tmp_path, api):
    keys = {BillKey(119, "hr", 1), BillKey(119, "hr", 3)}
    congressgov.fetch_congress(119, keys, tmp_path / "119", "KEY")
    api.asked.clear()
    api.updates[3] = "2026-03-01"
    congressgov.fetch_congress(119, keys, tmp_path / "119", "KEY")
    assert [path for path in api.asked if path != "/v3/bill/119"] == [
        "/v3/bill/119/hr/3", "/v3/bill/119/hr/3/summaries", "/v3/bill/119/hr/3/titles",
    ]
    assert json.loads((tmp_path / "119/hr3.json").read_text())["bill"]["updateDate"] == "2026-03-01"


def test_each_request_names_this_project(api, tmp_path):
    congressgov.fetch_congress(119, {BillKey(119, "hr", 1)}, tmp_path / "119", "KEY")
    assert api.agents == {congressgov.USER_AGENT}


def test_a_refused_key_stops_the_fetch_with_the_apis_error_code(tmp_path, monkeypatch):
    refused = {"error": {"code": "API_KEY_INVALID", "message": "An invalid api_key was supplied."}}
    body = io.BytesIO(json.dumps(refused).encode())

    def refuse(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 403, "Forbidden", {}, body)

    monkeypatch.setattr("urllib.request.urlopen", refuse)
    monkeypatch.setattr("votes.files.TRIES", 1)
    with pytest.raises(SystemExit, match="403, API_KEY_INVALID") as stopped:
        congressgov.fetch_congress(119, {BillKey(119, "hr", 1)}, tmp_path / "119", "SECRET")
    assert "SECRET" not in str(stopped.value)


def test_a_stalled_answer_is_asked_for_again(api, tmp_path, monkeypatch):
    serve = api.urlopen
    stalled = []

    def stall_once(request, timeout=None):
        assert timeout == congressgov.TIMEOUT
        if not stalled:
            stalled.append(request.full_url)
            raise TimeoutError("The read operation timed out")
        return serve(request, timeout)

    monkeypatch.setattr("urllib.request.urlopen", stall_once)
    monkeypatch.setattr("time.sleep", lambda _: None)
    congressgov.fetch_congress(119, {BillKey(119, "hr", 1)}, tmp_path / "119", "KEY")
    assert len(stalled) == 1 and (tmp_path / "119/hr1.json").exists()


def test_the_bill_fetch_stops_without_an_api_key(tmp_path, monkeypatch):
    monkeypatch.delenv(congressgov.API_KEY_VARIABLE, raising=False)
    with pytest.raises(SystemExit, match="CONGRESS_GOV_API_KEY"):
        fetch_bills(2026, tmp_path, date(2026, 12, 8))


def test_a_sample_fetches_that_many_bills_without_the_list(api, tmp_path):
    keys = {BillKey(119, "hr", number) for number in (1, 2, 3)}
    congressgov.fetch_congress(119, keys, tmp_path / "119", "KEY", sample=2)
    assert "/v3/bill/119" not in api.asked
    assert sorted(path.name for path in (tmp_path / "119").glob("*.json")) == ["hr1.json", "hr2.json"]


def test_a_sample_spreads_through_the_bill_types():
    keys = {BillKey(119, kind, number) for kind in ("hr", "s") for number in range(1, 11)}
    assert {key.bill_type for key in congressgov.sample_of(keys, 4)} == {"hr", "s"}


def test_the_bills_voted_on_are_read_from_the_saved_roll_calls():
    from dbt_runner import FIXTURES

    voted = congressgov.bills_voted(FIXTURES)
    assert BillKey(119, "s", 9999) in voted[119]
    assert BillKey(119, "hr", 9999) in voted[119]


def test_a_short_title_for_portions_of_a_bill_is_not_the_bills_name():
    titles = [
        {"titleType": "Short Title(s) as Passed House for portions of this bill", "title": "Folded In Act"},
        {"titleType": "Short Title(s) as Passed House", "title": "The Whole Bill Act"},
    ]
    assert short_title(titles) == "The Whole Bill Act"
    assert short_title(titles[:1]) is None


def test_a_bill_renamed_by_the_senate_takes_its_latest_name_not_the_house_one():
    titles = [
        {"titleType": "Short Title(s) from PCS (Placed on Senate Calendar) bill text", "title": "House Name Act"},
        {"titleType": "Short Title(s) as Passed House", "title": "House Name Act"},
        {"titleType": "Short Title(s) as Introduced", "title": "House Name Act"},
        {"titleType": "Short Title(s) from Engrossed Amendment Senate bill text", "title": "Senate Name Act"},
    ]
    assert short_title(titles) == "Senate Name Act"
    enrolled = [{"titleType": "Short Titles from ENR (Enrolled) bill text", "title": "Enrolled Name Act"}, *titles]
    assert short_title(enrolled) == "Enrolled Name Act"
    assert short_title(titles[:3]) == "House Name Act"
