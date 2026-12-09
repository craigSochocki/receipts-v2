"""Senate roll calls: reading the Senate's vote files and menus, and fetching whole sessions."""

import zipfile
from datetime import date, datetime

import pytest
from dbt_runner import FIXTURES

from fec.fetch_raw import fetch_votes
from votes import congress, files, senate
from votes.senate import Position, read_menu, read_roll_call, read_saved

VOTES = FIXTURES / "2026" / "senate_votes" / "119_2"

# Placeholder menu shaped like senate.gov's vote menus; not real votes.
MENU = b"""<?xml version="1.0" encoding="UTF-8"?>
<vote_summary><congress>119</congress><session>2</session><congress_year>2026</congress_year>
<votes>
<vote><vote_number>00003</vote_number><vote_date>09-Jan</vote_date><issue>S. 9999</issue></vote>
<vote><vote_number>00002</vote_number><vote_date>09-Jan</vote_date><issue>PN9999</issue></vote>
<vote><vote_number>00001</vote_number><vote_date>08-Jan</vote_date><issue>S. 9999</issue></vote>
</votes></vote_summary>"""


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    monkeypatch.setattr(files, "PAUSE", 0)


def read(roll: int) -> senate.RollCall:
    return read_roll_call((VOTES / f"vote_119_2_{roll:05d}.xml").read_bytes())


def test_a_vote_on_a_bill_reads_with_its_measure_totals_and_every_position():
    roll_call = read(1)
    assert (roll_call.congress, roll_call.session, roll_call.roll_number) == (119, 2, 1)
    assert roll_call.vote_date == date(2026, 1, 8)
    assert (roll_call.question, roll_call.result) == ("On Passage of the Bill", "Bill Passed")
    assert (roll_call.document_type, roll_call.document_number, roll_call.document_name) == ("S.", "9999", "S. 9999")
    assert roll_call.amendment_number is None
    assert (roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total) == (
        2, 1, 0, 0,
    )
    assert roll_call.positions[2] == Position(member_id="S903", party="D", state="YY", position="Nay")


def test_a_nomination_names_its_pn_number_and_counts_absent_as_not_voting():
    roll_call = read(2)
    assert (roll_call.document_type, roll_call.document_name) == ("PN", "PN9999")
    assert roll_call.not_voting_total == 1
    assert [position.position for position in roll_call.positions] == ["Yea", "Not Voting", "Nay"]


def test_the_vice_presidents_tie_breaking_vote_is_kept_on_the_roll_call_not_as_a_senator():
    roll_call = read(3)
    assert (roll_call.tie_breaker_by, roll_call.tie_breaker_vote) == ("The Vice President", "Yea")
    assert [position.member_id for position in roll_call.positions] == ["S901", "S902", "S903"]
    assert (roll_call.amendment_number, roll_call.amendment_purpose) == (
        "S.Amdt. 9998", "To make a placeholder change.",
    )
    assert (roll_call.amendment_to_document_number, roll_call.amendment_to_amendment_number) == (None, None)


AMENDMENT_ON_A_BILL = b"""<?xml version="1.0" encoding="UTF-8"?>
<roll_call_vote><congress>119</congress><session>2</session><congress_year>2026</congress_year>
<vote_number>00004</vote_number><vote_date>January 9, 2026, 04:00 PM</vote_date>
<modify_date>January 9, 2026, 04:05 PM</modify_date><question>On the Amendment</question>
<vote_title>Placeholder Amdt. No. 9997</vote_title><majority_requirement>1/2</majority_requirement>
<vote_result>Amendment Agreed to</vote_result>
<document><document_type>S.Amdt.</document_type><document_number></document_number><document_name></document_name></document>
<amendment><amendment_number>S.Amdt. 9997</amendment_number>
<amendment_to_document_number>S. 9999</amendment_to_document_number>
<amendment_purpose>In the nature of a substitute.</amendment_purpose></amendment>
<count><yeas>2</yeas><nays>1</nays><present>0</present><absent>0</absent></count>
<members><member><lis_member_id>S901</lis_member_id><party>R</party><state>XX</state><vote_cast>Yea</vote_cast></member></members>
</roll_call_vote>"""


def test_an_amendment_vote_names_the_document_it_amends():
    roll_call = read_roll_call(AMENDMENT_ON_A_BILL)
    assert roll_call.amendment_number == "S.Amdt. 9997"
    assert roll_call.amendment_to_document_number == "S. 9999"
    assert roll_call.amendment_to_amendment_number is None
    assert roll_call.document_name is None


def test_a_vote_with_no_tie_has_no_tie_breaker():
    assert (read(1).tie_breaker_by, read(1).tie_breaker_vote) == (None, None)


def test_the_modify_date_is_kept_so_a_corrected_file_shows():
    assert read(3).modified_at == datetime(2026, 1, 12, 9, 0)


def test_a_page_that_is_not_a_vote_file_is_refused():
    with pytest.raises(ValueError, match="not a Senate roll-call vote file"):
        read_roll_call(b"<html><body>Not found</body></html>")


def test_the_menu_lists_the_sessions_vote_numbers_in_order():
    assert read_menu(MENU) == [1, 2, 3]


@pytest.mark.parametrize(
    ("day", "expected"),
    [(date(2017, 1, 3), 115), (date(2026, 12, 8), 119), (date(2027, 1, 2), 119), (date(2027, 1, 4), 120)],
)
def test_the_congress_sitting_follows_the_calendar(day, expected):
    assert congress.current(day) == expected


def test_a_congress_runs_two_calendar_years_one_session_each():
    assert congress.years(115) == (2017, 2018)
    assert congress.sessions_begun(119, date(2025, 6, 1)) == [(1, 2025)]
    assert congress.sessions_begun(119, date(2026, 12, 8)) == [(1, 2025), (2, 2026)]


def test_each_saved_vote_keeps_the_senate_address_it_came_from():
    assert [url for _, url in read_saved(FIXTURES)] == [
        f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote1192/vote_119_2_0000{roll}.xml"
        for roll in (1, 2, 3)
    ]


def fake_senate(menus: dict[tuple[int, int], bytes]):
    def fetch(url: str) -> bytes | None:
        for (number, session), menu in menus.items():
            if url == senate.menu_url(number, session):
                return menu
            for roll in (1, 2, 3):
                if url == senate.vote_url(number, session, roll):
                    return (VOTES / f"vote_119_2_{roll:05d}.xml").read_bytes()
        return None

    return fetch


def test_a_session_is_fetched_whole_and_packed_into_one_zip(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): MENU}))
    archive = senate.fetch_session(119, 2, tmp_path / "119_2")
    assert archive == tmp_path / "119_2.zip"
    with zipfile.ZipFile(archive) as packed:
        assert packed.namelist() == [f"vote_119_2_0000{roll}.xml" for roll in (1, 2, 3)]


def test_a_session_with_no_menu_yet_has_nothing_to_pack(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({}))
    assert senate.fetch_session(119, 2, tmp_path / "119_2") is None


def test_a_vote_on_the_menu_that_is_not_served_fails_the_fetch(tmp_path, monkeypatch):
    menu = MENU.replace(b"00003", b"00004")
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): menu}))
    with pytest.raises(FileNotFoundError, match="vote_119_2_00004.xml"):
        senate.fetch_session(119, 2, tmp_path / "119_2")


def test_the_nightly_fetch_packs_each_session_of_the_congress_sitting(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 1): MENU, (119, 2): MENU}))
    raw_files = fetch_votes(senate.KEY, 2026, tmp_path, date(2026, 12, 8))
    assert [(raw_file.path, raw_file.rows, raw_file.url) for raw_file in raw_files] == [
        (
            f"2026/senate_votes/119_{session}.zip",
            3,
            f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote119{session}/vote_119_{session}_{{NNNNN}}.xml",
        )
        for session in (1, 2)
    ]


class StoredSession:
    """Last night, as the fetch sees it: one stored zip of the session's three votes."""

    snapshot_id = "2026-12-07"

    def __init__(self, archive):
        self.archive = archive

    def find(self, key, url):
        return {"path": "2026/senate_votes/119_2.zip"} if url == senate.session_url(119, 2) else None

    def restore(self, entry, raw_dir):
        (raw_dir / entry["path"]).parent.mkdir(parents=True, exist_ok=True)
        (raw_dir / entry["path"]).write_bytes(self.archive.read_bytes())
        return True


def test_last_nights_zip_is_kept_and_only_its_newest_votes_are_fetched_again(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): MENU}))
    stored = senate.fetch_session(119, 2, tmp_path / "stored" / "119_2")
    fetched = []
    serve = fake_senate({(119, 2): MENU})

    def counting_fetch(url):
        fetched.append(url)
        return serve(url)

    monkeypatch.setattr(senate, "fetch", counting_fetch)
    monkeypatch.setattr("fec.fetch_raw.VOTES_REFETCHED", 1)
    [raw_file] = fetch_votes(senate.KEY, 2026, tmp_path / "raw", date(2026, 3, 1), StoredSession(stored))
    assert fetched == [senate.menu_url(119, 1), senate.menu_url(119, 2), senate.vote_url(119, 2, 3)]
    assert raw_file.rows == 3


def test_a_vote_file_that_is_not_well_formed_fails_the_fetch_naming_its_address(tmp_path, monkeypatch):
    broken = b"<roll_call_vote><congress>119</congress></roll_call_vote"
    monkeypatch.setattr(senate, "fetch", lambda url: broken)
    with pytest.raises(ValueError, match=senate.vote_url(119, 2, 7)):
        senate.save_vote(tmp_path, 119, 2, 7)
