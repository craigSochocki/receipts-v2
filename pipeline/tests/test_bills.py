"""Bills from Congress.gov: which bill a roll call was on, fetching each voted bill, and reading it."""

import json
import urllib.parse
from datetime import date

import pytest

from bills import congressgov
from bills.keys import (
    AmendmentVote,
    BillKey,
    amendment_of_house_roll_call,
    of_house_roll_call,
    of_senate_roll_call,
)
from bills.read import congressgov_url, read_amendments, read_bill
from fec.fetch_raw import fetch_bills
from votes import house

# Placeholder records shaped like Congress.gov's API answers; not real bills.
SUMMARY_HTML = (
    "<p><strong>Placeholder Act of 2026</strong></p> <p>This bill requires the U.S. Postal Service to"
    " do a placeholder thing. It also does another.</p> <p>Second paragraph.</p>"
)


def bill_record(number: int, update: str = "2026-01-01") -> dict:
    return {
        "congress": 119,
        "type": "HR",
        "number": str(number),
        "title": f"Placeholder Act {number}",
        "updateDate": update,
        "introducedDate": "2026-01-02",
        "sponsors": [{"bioguideId": "X000001"}],
        "cosponsors": {"count": 3},
        "policyArea": {"name": "Placeholder Policy"},
        "latestAction": {"actionDate": "2026-02-03", "text": "Passed House."},
    }


def listed(number: int, update: str = "2026-01-01") -> dict:
    return {"congress": 119, "type": "HR", "number": str(number), "updateDate": update}


HOUSE_AND_SENATE_AMENDMENTS = [
    {
        "type": "HAMDT",
        "number": "10",
        "description": "Placeholder: cuts a placeholder fund by $1.",
        "latestAction": {
            "actionDate": "2026-02-01",
            "text": "On agreeing to the Placeholder amendment (A001) Failed by recorded vote: 1 - 2"
            " (Roll no. 7).",
        },
    },
    {
        "type": "HAMDT",
        "number": "11",
        "description": "Placeholder: adds a placeholder report.",
        "latestAction": {
            "actionDate": "2026-02-02",
            "text": "Motion to reconsider laid on the table.",
        },
    },
    {
        "type": "HAMDT",
        "number": "12",
        "description": "Placeholder: never voted on.",
        "latestAction": {
            "actionDate": "2026-02-02",
            "text": "Amendment (A002) offered by Mr. Sample.",
        },
    },
    {
        "type": "SAMDT",
        "number": "500",
        "purpose": "To make a placeholder change.",
        "latestAction": {
            "actionDate": "2026-02-03",
            "text": "Amendment SA 500 agreed to in Senate.",
        },
    },
]
AMENDMENT_ACTIONS = {
    "11": [
        {
            "text": "On agreeing to the Sample amendment (A003) Agreed to by recorded vote: 2 - 1 (Roll no. 8)."
        },
        {"text": "Amendment (A003) offered by Ms. Sample."},
    ],
    "12": [{"text": "Amendment (A002) offered by Mr. Sample."}],
}


class FakeCongressGov:
    """Serves a list of bills 1 to 3, each bill's record, and bill 1's amendments; counts what it was asked for.

    Bill 1's House amendments: H.Amdt. 10 is the 1st offered and its latest action says so; H.Amdt. 11 is the
    3rd, but its latest action is a later step, so only its own actions name its place. S.Amdt. 500 is the
    Senate's.
    """

    def __init__(self) -> None:
        self.updates = {1: "2026-01-01", 2: "2026-01-01", 3: "2026-01-01"}
        self.asked: list[str] = []
        self.keys: set[str | None] = set()

    def urlopen(self, request, timeout=None):
        url = urllib.parse.urlsplit(request.full_url)
        self.asked.append(url.path)
        self.keys.add(request.get_header("X-api-key"))
        assert "api_key" not in url.query
        query = urllib.parse.parse_qs(url.query)
        if url.path.startswith("/v3/amendment/"):
            return FakeResponse(json.dumps(self.amendment(url.path, query)).encode())
        parts = url.path.removeprefix("/v3/bill/").split("/")
        if len(parts) == 1:
            bills = [listed(number, update) for number, update in self.updates.items()]
            offset, limit = int(query["offset"][0]), int(query["limit"][0])
            body = {"bills": bills[offset : offset + limit], "pagination": {"count": len(bills)}}
        elif len(parts) == 3:
            body = {"bill": bill_record(int(parts[2]), self.updates[int(parts[2])])}
        elif parts[3] == "amendments":
            body = page(HOUSE_AND_SENATE_AMENDMENTS if parts[2] == "1" else [], "amendments", query)
        elif parts[3] == "summaries":
            body = {
                "summaries": [
                    {"versionCode": "00", "actionDate": "2026-01-02", "text": SUMMARY_HTML}
                ]
            }
        else:
            body = {
                "titles": [
                    {
                        "titleType": "Short Titles as Introduced",
                        "title": f"Placeholder Act {parts[2]}",
                    }
                ]
            }
        return FakeResponse(json.dumps(body).encode())

    def amendment(self, path: str, query: dict) -> dict:
        _, _, _, congress, kind, number, *rest = path.split("/")
        if rest:
            return page(AMENDMENT_ACTIONS.get(number, []), "actions", query)
        [listed] = [
            entry
            for entry in HOUSE_AND_SENATE_AMENDMENTS
            if entry["number"] == number and entry["type"].lower() == kind
        ]
        sponsor = {"bioguideId": f"X0000{number}", "fullName": f"Rep. Placeholder {number}"}
        return {"amendment": {**listed, "congress": int(congress), "sponsors": [sponsor]}}


def page(items: list[dict], field: str, query: dict) -> dict:
    offset, limit = int(query["offset"][0]), int(query["limit"][0])
    return {field: items[offset : offset + limit], "pagination": {"count": len(items)}}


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
        congress=119,
        session=1,
        roll_number=1,
        vote_date=date(2025, 1, 3),
        question="On Passage",
        vote_type="YEA-AND-NAY",
        result="Passed",
        legis_num=legis_num,
        description=None,
        amendment_num=None,
        amendment_author=None,
        yea_total=None,
        nay_total=None,
        present_total=None,
        not_voting_total=None,
        positions=(),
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
    bill = read_bill(
        BillKey(119, "hr", 1),
        {
            "bill": bill_record(1),
            "summaries": [{"versionCode": "00", "actionDate": "2026-01-02", "text": SUMMARY_HTML}],
            "titles": [
                {"titleType": "Short Titles as Introduced", "title": "Introduced Name Act"},
                {"titleType": "Short Titles as Enacted", "title": "Enacted Name Act"},
            ],
        },
    )
    assert (
        bill.summary_first_sentence
        == "This bill requires the U.S. Postal Service to do a placeholder thing."
    )
    assert bill.summary_text is not None and bill.summary_text.startswith(
        "Placeholder Act of 2026\n\nThis bill"
    )
    assert bill.short_title == "Enacted Name Act"
    assert (bill.summary_as_of, bill.sponsor_bioguide_id, bill.cosponsor_count) == (
        date(2026, 1, 2),
        "X000001",
        3,
    )


def test_a_bill_with_no_summary_reads_none_so_the_card_says_no_summary_yet():
    bill = read_bill(BillKey(119, "hr", 1), {"bill": bill_record(1), "summaries": [], "titles": []})
    assert (bill.summary_text, bill.summary_first_sentence, bill.short_title) == (None, None, None)


def test_the_newest_summary_is_the_one_read():
    older = {"versionCode": "00", "actionDate": "2025-01-01", "text": "<p>Old one.</p>"}
    newer = {"versionCode": "36", "actionDate": "2026-05-01", "text": "<p>New one.</p>"}
    bill = read_bill(
        BillKey(119, "hr", 1), {"bill": bill_record(1), "summaries": [newer, older], "titles": []}
    )
    assert (bill.summary_first_sentence, bill.summary_version) == ("New one.", "36")


def test_a_bills_page_is_its_congressgov_address():
    assert (
        congressgov_url(BillKey(119, "hjres", 7))
        == "https://www.congress.gov/bill/119th-congress/house-joint-resolution/7"
    )
    assert (
        congressgov_url(BillKey(111, "s", 1))
        == "https://www.congress.gov/bill/111th-congress/senate-bill/1"
    )


def test_each_voted_bill_is_saved_with_its_list_entry_and_packed(tmp_path, api):
    bills = {BillKey(119, "hr", 1): set(), BillKey(119, "hr", 3): set()}
    archive = congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    saved = json.loads((tmp_path / "119/hr1.json").read_text())
    assert saved["listed"] == listed(1)
    assert saved["summaries"][0]["versionCode"] == "00"
    assert not (tmp_path / "119/hr2.json").exists()
    assert archive == tmp_path / "119.zip"
    assert api.keys == {"KEY"}


def test_an_unchanged_bill_is_not_asked_for_again_and_a_changed_one_is(tmp_path, api):
    bills = {BillKey(119, "hr", 1): set(), BillKey(119, "hr", 3): set()}
    congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    api.asked.clear()
    api.updates[3] = "2026-03-01"
    congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    assert [path for path in api.asked if path != "/v3/bill/119"] == [
        "/v3/bill/119/hr/3",
        "/v3/bill/119/hr/3/summaries",
        "/v3/bill/119/hr/3/titles",
    ]
    assert json.loads((tmp_path / "119/hr3.json").read_text())["bill"]["updateDate"] == "2026-03-01"


def test_the_bill_fetch_stops_without_an_api_key(tmp_path, monkeypatch):
    monkeypatch.delenv(congressgov.API_KEY_VARIABLE, raising=False)
    with pytest.raises(SystemExit, match="CONGRESS_GOV_API_KEY"):
        fetch_bills(2026, tmp_path)


def test_the_bills_voted_on_are_read_from_the_saved_roll_calls():
    from dbt_runner import FIXTURES

    voted = congressgov.bills_voted(FIXTURES)
    assert BillKey(119, "s", 9999) in voted[119]
    assert BillKey(119, "hr", 9999) in voted[119]


def test_a_house_amendment_vote_names_its_place_in_the_bills_floor_consideration():
    roll_call = house_roll_call("H R 1")
    assert amendment_of_house_roll_call(roll_call) is None
    on_amendment = house.RollCall(**{**roll_call.__dict__, "amendment_num": "33"})
    assert amendment_of_house_roll_call(on_amendment) == AmendmentVote("H", 33)


def test_each_voted_amendment_is_found_and_saved_with_its_bill(tmp_path, api):
    votes = {AmendmentVote("H", 1), AmendmentVote("H", 3), AmendmentVote("S", 500)}
    congressgov.fetch_congress(119, {BillKey(119, "hr", 1): votes}, tmp_path / "119", "KEY")
    saved = json.loads((tmp_path / "119/hr1.json").read_text())
    found = {
        tuple(entry["vote"]): entry["amendment"]["number"] for entry in saved["voted_amendments"]
    }
    assert found == {("H", 1): "10", ("H", 3): "11", ("S", 500): "500"}
    # H.Amdt. 10 was found from its latest action, so only H.Amdt. 11's and 12's actions were asked for,
    # in list order, stopping once every place was found.
    assert [path for path in api.asked if path.endswith("/actions")] == [
        "/v3/amendment/119/hamdt/11/actions"
    ]


def test_an_amendment_vote_whose_amendment_isnt_found_is_saved_without_a_record(tmp_path, api):
    votes = {AmendmentVote("H", 9)}
    congressgov.fetch_congress(119, {BillKey(119, "hr", 1): votes}, tmp_path / "119", "KEY")
    saved = json.loads((tmp_path / "119/hr1.json").read_text())
    assert saved["voted_amendments"] == [{"vote": ["H", 9], "amendment": None}]
    [amendment] = read_amendments(BillKey(119, "hr", 1), saved)
    assert (amendment.amendment_number, amendment.description) == (None, None)


def test_a_bill_is_fetched_again_when_a_new_amendment_vote_on_it_is_saved(tmp_path, api):
    bills = {BillKey(119, "hr", 1): {AmendmentVote("H", 1)}}
    congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    api.asked.clear()
    congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    assert set(api.asked) == {"/v3/bill/119"}
    bills[BillKey(119, "hr", 1)].add(AmendmentVote("S", 500))
    congressgov.fetch_congress(119, bills, tmp_path / "119", "KEY")
    assert "/v3/amendment/119/samdt/500" in api.asked


def test_an_amendment_reads_what_it_does_who_offered_it_and_its_page(tmp_path, api):
    votes = {AmendmentVote("H", 1), AmendmentVote("S", 500)}
    congressgov.fetch_congress(119, {BillKey(119, "hr", 1): votes}, tmp_path / "119", "KEY")
    saved = json.loads((tmp_path / "119/hr1.json").read_text())
    house_amendment, senate_amendment = read_amendments(BillKey(119, "hr", 1), saved)
    assert house_amendment.description == "Placeholder: cuts a placeholder fund by $1."
    assert house_amendment.sponsor_bioguide_id == "X000010"
    assert (
        house_amendment.congressgov_url
        == "https://www.congress.gov/amendment/119th-congress/house-amendment/10"
    )
    assert senate_amendment.description == "To make a placeholder change."
    assert (
        senate_amendment.congressgov_url
        == "https://www.congress.gov/amendment/119th-congress/senate-amendment/500"
    )


def test_the_amendments_voted_on_are_read_from_the_saved_roll_calls():
    from dbt_runner import FIXTURES

    voted = congressgov.bills_voted(FIXTURES)
    assert voted[119][BillKey(119, "s", 9999)] == {AmendmentVote("S", 9998)}
    assert voted[119][BillKey(119, "hr", 9999)] == {AmendmentVote("H", 1)}
