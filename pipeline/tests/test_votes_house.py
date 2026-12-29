"""House roll calls: reading the Clerk's vote files, finding the newest roll and fetching a whole year."""

import io
import shutil
import urllib.error
import zipfile
from datetime import date

import pytest
from dbt_runner import FIXTURES

from fec.fetch_raw import fetch_votes, write_manifest
from publish.__main__ import publish_raw
from publish.reuse import last_night
from publish.store import LocalStore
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


AMENDMENT_VOTE = b"""<?xml version="1.0" encoding="UTF-8"?>
<rollcall-vote><vote-metadata><majority>R</majority><congress>119</congress><session>1st</session>
<rollcall-num>9</rollcall-num><legis-num>H R 9999</legis-num>
<vote-question>On Agreeing to the Amendment</vote-question>
<amendment-num>25</amendment-num><amendment-author>Placeholder of Wisconsin Part A Amendment No. 316</amendment-author>
<vote-type>RECORDED VOTE</vote-type><vote-result>Failed</vote-result>
<action-date>7-Jan-2026</action-date><action-time time-etz="15:40">3:40 PM</action-time>
<vote-desc></vote-desc><vote-totals><totals-by-vote><total-stub>Totals</total-stub><yea-total>1</yea-total>
<nay-total>2</nay-total><present-total>0</present-total><not-voting-total>0</not-voting-total></totals-by-vote>
</vote-totals></vote-metadata><vote-data></vote-data></rollcall-vote>"""


def test_an_amendment_vote_reads_its_number_and_author():
    roll_call = read_roll_call(AMENDMENT_VOTE)
    assert (roll_call.amendment_number, roll_call.amendment_author) == (
        "25", "Placeholder of Wisconsin Part A Amendment No. 316",
    )
    assert roll_call.legis_num == "H R 9999"


def test_a_passage_vote_has_no_amendment_fields():
    roll_call = read_roll_call((ROLLS / "roll002.xml").read_bytes())
    assert (roll_call.amendment_number, roll_call.amendment_author) == (None, None)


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


def fetch_house_night(tmp_path, name, snapshot):
    """One night's House votes, fetched into their own folder and stored in the shared bucket."""
    bucket, raw_dir = LocalStore(tmp_path / "bucket"), tmp_path / name
    raw_files = fetch_votes(house.KEY, 2026, raw_dir, date(2025, 12, 1), last_night(bucket))
    write_manifest(raw_dir, 2026, raw_files)
    publish_raw(bucket, raw_dir, snapshot)
    return raw_files


def roll_2025_served_until(newest, then=None):
    """The Clerk with 2025 rolls up to newest; past it, no such roll, or an HTTP status if given."""

    def fetch_roll(year, roll):
        if roll <= newest:
            return (ROLLS / f"roll{roll:03d}.xml").read_bytes()
        if then is not None:
            raise urllib.error.HTTPError(house.roll_url(year, roll), then, "down", {}, None)
        return None

    return fetch_roll


def test_a_clerk_outage_keeps_last_nights_votes_for_one_night_only(tmp_path, monkeypatch):
    monkeypatch.setattr("fec.fetch_raw.VOTES_REFETCHED", 1)
    monkeypatch.setattr(house, "fetch_roll", roll_2025_served_until(2))
    [first] = fetch_house_night(tmp_path, "night1", "2026-12-28")

    monkeypatch.setattr(house, "fetch_roll", roll_2025_served_until(3, then=500))
    [second] = fetch_house_night(tmp_path, "night2", "2026-12-29")
    assert (second.sha256, second.reused_from) == (first.sha256, "2026-12-28")
    saved = (tmp_path / "night2/2026/house_votes/2025").glob("*.xml")
    assert sorted(path.name for path in saved) == ["roll001.xml", "roll002.xml"]

    with pytest.raises(urllib.error.HTTPError):
        fetch_house_night(tmp_path, "night3", "2026-12-30")


def test_a_clerk_refusal_still_fails_the_night(tmp_path, monkeypatch):
    monkeypatch.setattr(house, "fetch_roll", roll_2025_served_until(2))
    fetch_house_night(tmp_path, "night1", "2026-12-28")
    monkeypatch.setattr(house, "fetch_roll", roll_2025_served_until(2, then=403))
    with pytest.raises(urllib.error.HTTPError):
        fetch_house_night(tmp_path, "night2", "2026-12-29")


def clerk_answering_500(newest):
    """The Clerk as it answered on Dec 29, 2026: a 500 for every roll past the newest."""
    message = b"The vote file could not be read. Please try again later."

    def urlopen(url, timeout):
        roll = int(url.removesuffix(".xml")[-3:])
        if roll > newest:
            raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, io.BytesIO(message))
        return io.BytesIO((ROLLS / f"roll{roll:03d}.xml").read_bytes())

    return urlopen


@pytest.fixture
def no_waiting(monkeypatch):
    monkeypatch.setattr(files.time, "sleep", lambda seconds: None)


def test_the_clerks_500_for_a_roll_it_lacks_ends_the_year(tmp_path, monkeypatch, no_waiting):
    monkeypatch.setattr("urllib.request.urlopen", clerk_answering_500(newest=3))
    with zipfile.ZipFile(house.fetch_year(2026, tmp_path / "2026")) as packed:
        assert packed.namelist() == ["roll001.xml", "roll002.xml", "roll003.xml"]


def test_a_clerk_serving_fewer_rolls_than_known_keeps_last_nights(tmp_path, monkeypatch, no_waiting):
    monkeypatch.setattr("fec.fetch_raw.VOTES_REFETCHED", 1)
    monkeypatch.setattr("urllib.request.urlopen", clerk_answering_500(newest=3))
    [first] = fetch_house_night(tmp_path, "night1", "2026-12-28")
    monkeypatch.setattr("urllib.request.urlopen", clerk_answering_500(newest=0))
    [second] = fetch_house_night(tmp_path, "night2", "2026-12-29")
    assert (second.sha256, second.rows, second.reused_from) == (first.sha256, 3, "2026-12-28")


def test_a_finished_year_with_no_votes_served_fails(tmp_path, monkeypatch, no_waiting):
    monkeypatch.setattr("urllib.request.urlopen", clerk_answering_500(newest=0))
    with pytest.raises(ConnectionError, match="0 rolls of 2025"):
        fetch_votes(house.KEY, 2026, tmp_path, date(2026, 1, 5))
