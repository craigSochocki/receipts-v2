"""Senate roll calls: reading the Senate's vote files and menus, and fetching a session's newest votes."""

from datetime import date, datetime

import pytest
from dbt_runner import FIXTURES

from votes import senate
from votes.senate import Position, congress_session, read_cycle, read_menu, read_roll_call

VOTES = FIXTURES / "2026" / "senate_votes" / "119_2"

# Placeholder menu shaped like senate.gov's vote menus; not real votes.
MENU = b"""<?xml version="1.0" encoding="UTF-8"?>
<vote_summary><congress>119</congress><session>2</session><congress_year>2026</congress_year>
<votes>
<vote><vote_number>00003</vote_number><vote_date>09-Jan</vote_date><issue>S. 9999</issue></vote>
<vote><vote_number>00002</vote_number><vote_date>09-Jan</vote_date><issue>PN9999</issue></vote>
<vote><vote_number>00001</vote_number><vote_date>08-Jan</vote_date><issue>S. 9999</issue></vote>
</votes></vote_summary>"""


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
    [(date(2017, 1, 3), (115, 1)), (date(2026, 12, 8), (119, 2)), (date(2027, 1, 4), (120, 1))],
)
def test_the_congress_and_session_follow_the_calendar(day, expected):
    assert congress_session(day) == expected


def test_each_saved_vote_keeps_the_senate_address_it_came_from():
    assert [url for _, url in read_cycle(FIXTURES, 2026)] == [
        f"https://www.senate.gov/legislative/LIS/roll_call_votes/vote1192/vote_119_2_0000{roll}.xml"
        for roll in (1, 2, 3)
    ]


def fake_senate(menus: dict[tuple[int, int], bytes]):
    def fetch(url: str) -> bytes | None:
        for (congress, session), menu in menus.items():
            if url == senate.menu_url(congress, session):
                return menu
            for roll in (1, 2, 3):
                if url == senate.vote_url(congress, session, roll):
                    return (VOTES / f"vote_119_2_{roll:05d}.xml").read_bytes()
        return None

    return fetch


def test_fetching_keeps_the_sessions_newest_votes(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): MENU}))
    paths = senate.fetch_latest(2026, tmp_path, count=2, today=date(2026, 3, 1))
    assert [path.relative_to(tmp_path).as_posix() for path in paths] == [
        "2026/senate_votes/119_2/vote_119_2_00002.xml",
        "2026/senate_votes/119_2/vote_119_2_00003.xml",
    ]


def test_before_the_first_vote_of_a_session_the_session_before_stands_in(tmp_path, monkeypatch):
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): MENU}))
    paths = senate.fetch_latest(2026, tmp_path, count=25, today=date(2027, 1, 2))
    assert [path.name for path in paths] == [f"vote_119_2_0000{roll}.xml" for roll in (1, 2, 3)]


def test_a_vote_on_the_menu_that_is_not_served_fails_the_fetch(tmp_path, monkeypatch):
    menu = MENU.replace(b"00003", b"00004")
    monkeypatch.setattr(senate, "fetch", fake_senate({(119, 2): menu}))
    with pytest.raises(FileNotFoundError, match="vote_119_2_00004.xml"):
        senate.fetch_latest(2026, tmp_path, count=25, today=date(2026, 3, 1))
