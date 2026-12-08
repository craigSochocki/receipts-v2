"""House roll calls: reading the Clerk's vote files, finding the newest roll and fetching a whole year."""

import shutil
import zipfile
from datetime import date

import pytest
from dbt_runner import FIXTURES

from votes import files, house
from votes.house import Position, latest_roll, read_roll_call, read_saved

ROLLS = FIXTURES / "2026" / "house_votes" / "2026"


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    monkeypatch.setattr(files, "PAUSE", 0)


def test_a_passage_vote_reads_with_its_totals_and_every_position():
    roll_call = read_roll_call((ROLLS / "roll002.xml").read_bytes())
    assert (roll_call.congress, roll_call.session, roll_call.roll_number) == (119, 2, 2)
    assert roll_call.vote_date == date(2026, 1, 7)
    assert (roll_call.question, roll_call.result, roll_call.legis_num) == ("On Passage", "Passed", "H R 9999")
    assert roll_call.description == "Placeholder Act of 2026"
    assert (roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total) == (
        1, 1, 0, 0,
    )
    assert roll_call.positions[1] == Position(member_id="P000001", party="D", state="XX", position="Nay")


def test_a_quorum_call_has_no_measure_and_keeps_present_as_filed():
    roll_call = read_roll_call((ROLLS / "roll001.xml").read_bytes())
    assert (roll_call.legis_num, roll_call.description, roll_call.result) == (None, None, None)
    assert [position.position for position in roll_call.positions] == ["Present", "Not Voting"]


def test_aye_and_no_stay_as_the_file_words_them():
    roll_call = read_roll_call((ROLLS / "roll003.xml").read_bytes())
    assert [position.position for position in roll_call.positions] == ["Aye", "No"]


def test_a_page_that_is_not_a_vote_file_is_refused():
    with pytest.raises(ValueError, match="not a House roll-call vote file"):
        read_roll_call(b"<html><body>Not found</body></html>")


def test_each_saved_roll_call_keeps_the_clerk_address_it_came_from():
    assert [url for _, url in read_saved(FIXTURES)] == [
        "https://clerk.house.gov/evs/2026/roll001.xml",
        "https://clerk.house.gov/evs/2026/roll002.xml",
        "https://clerk.house.gov/evs/2026/roll003.xml",
    ]


def test_a_roll_saved_in_two_places_is_read_once(tmp_path):
    shutil.copytree(FIXTURES / "2026" / "house_votes", tmp_path / "2026" / "house_votes")
    shutil.copytree(FIXTURES / "2026" / "house_votes", tmp_path / "votes-closed" / "house_votes")
    assert [roll_call.roll_number for roll_call, _ in read_saved(tmp_path)] == [1, 2, 3]


@pytest.mark.parametrize("newest", [0, 1, 2, 3, 7, 8, 333, 1024])
def test_the_newest_roll_is_found_without_reading_every_roll(newest):
    asked = []

    def exists(roll):
        asked.append(roll)
        return roll <= newest

    assert latest_roll(exists) == newest
    assert len(asked) <= 25


def served_rolls(newest: int):
    calls = []

    def fetch_roll(year, roll):
        calls.append((year, roll))
        return (ROLLS / f"roll{roll:03d}.xml").read_bytes() if year == 2026 and roll <= newest else None

    return fetch_roll, calls


def test_a_year_is_fetched_whole_each_roll_once_and_packed_into_one_zip(tmp_path, monkeypatch):
    fetch_roll, calls = served_rolls(3)
    monkeypatch.setattr(house, "fetch_roll", fetch_roll)
    archive = house.fetch_year(2026, tmp_path / "2026")
    assert archive == tmp_path / "2026.zip"
    with zipfile.ZipFile(archive) as packed:
        assert packed.namelist() == ["roll001.xml", "roll002.xml", "roll003.xml"]
        assert packed.read("roll002.xml") == (ROLLS / "roll002.xml").read_bytes()
    assert len(calls) == len(set(calls))


def test_the_same_rolls_pack_to_the_same_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(house, "fetch_roll", served_rolls(3)[0])
    first = house.fetch_year(2026, tmp_path / "first" / "2026").read_bytes()
    second = house.fetch_year(2026, tmp_path / "second" / "2026").read_bytes()
    assert first == second


def test_a_year_with_no_roll_yet_has_nothing_to_pack(tmp_path, monkeypatch):
    monkeypatch.setattr(house, "fetch_roll", served_rolls(0)[0])
    assert house.fetch_year(2026, tmp_path / "2026") is None
    assert not (tmp_path / "2026").exists()
