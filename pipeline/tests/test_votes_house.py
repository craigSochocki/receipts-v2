"""House roll calls: reading the Clerk's vote files and finding the newest roll."""

from datetime import date

import pytest
from dbt_runner import FIXTURES

from votes import house
from votes.house import Position, latest_roll, read_cycle, read_roll_call

ROLLS = FIXTURES / "2026" / "house_votes" / "2026"


def test_a_passage_vote_reads_with_its_totals_and_every_position():
    roll_call = read_roll_call((ROLLS / "roll002.xml").read_bytes())
    assert (roll_call.congress, roll_call.session, roll_call.roll_number) == (119, 2, 2)
    assert roll_call.vote_date == date(2026, 1, 7)
    assert (roll_call.question, roll_call.result, roll_call.legis_num) == ("On Passage", "Passed", "H R 9999")
    assert roll_call.description == "Placeholder Act of 2026"
    assert (roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total) == (
        2, 1, 0, 0,
    )
    assert roll_call.positions[2] == Position(member_id="X000003", party="D", state="YY", position="Nay")


def test_a_quorum_call_has_no_measure_and_keeps_present_as_filed():
    roll_call = read_roll_call((ROLLS / "roll001.xml").read_bytes())
    assert (roll_call.legis_num, roll_call.description, roll_call.result) == (None, None, None)
    assert [position.position for position in roll_call.positions] == ["Present", "Present", "Not Voting"]


def test_aye_and_no_stay_as_the_file_words_them():
    roll_call = read_roll_call((ROLLS / "roll003.xml").read_bytes())
    assert [position.position for position in roll_call.positions] == ["Aye", "No", "No"]


def test_a_page_that_is_not_a_vote_file_is_refused():
    with pytest.raises(ValueError, match="not a House roll-call vote file"):
        read_roll_call(b"<html><body>Not found</body></html>")


def test_each_saved_roll_call_keeps_the_clerk_address_it_came_from():
    roll_calls = read_cycle(FIXTURES, 2026)
    assert [url for _, url in roll_calls] == [
        "https://clerk.house.gov/evs/2026/roll001.xml",
        "https://clerk.house.gov/evs/2026/roll002.xml",
        "https://clerk.house.gov/evs/2026/roll003.xml",
    ]


@pytest.mark.parametrize("newest", [0, 1, 2, 3, 7, 8, 333, 1024])
def test_the_newest_roll_is_found_without_reading_every_roll(newest):
    asked = []

    def exists(roll):
        asked.append(roll)
        return roll <= newest

    assert latest_roll(exists) == newest
    assert len(asked) <= 25


def test_fetching_keeps_the_newest_rolls_and_reads_each_once(tmp_path, monkeypatch):
    calls = []

    def fetch_roll(year, roll):
        calls.append((year, roll))
        return (ROLLS / f"roll{roll:03d}.xml").read_bytes() if year == 2026 and roll <= 3 else None

    monkeypatch.setattr(house, "fetch_roll", fetch_roll)
    paths = house.fetch_latest(2026, tmp_path, count=2, today=date(2026, 3, 1))
    assert [path.relative_to(tmp_path).as_posix() for path in paths] == [
        "2026/house_votes/2026/roll002.xml",
        "2026/house_votes/2026/roll003.xml",
    ]
    assert len(calls) == len(set(calls))


def test_before_the_first_roll_of_a_year_the_year_before_stands_in(tmp_path, monkeypatch):
    def fetch_roll(year, roll):
        return (ROLLS / f"roll{roll:03d}.xml").read_bytes() if year == 2026 and roll <= 3 else None

    monkeypatch.setattr(house, "fetch_roll", fetch_roll)
    paths = house.fetch_latest(2026, tmp_path, count=25, today=date(2027, 1, 2))
    assert [path.name for path in paths] == ["roll001.xml", "roll002.xml", "roll003.xml"]
