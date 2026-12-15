"""The story file, version 2: both Congresses seat by seat, with each seat's party and clean marks.

The second world moves Michigan's 1st District to the other party and credits one race to civicAPI.
"""

import json

import pytest
from dbt_runner import build, copy_fixtures, query

from model.screens import SCREENS
from publish.check import check_screen

pytestmark = pytest.mark.dbt

AS_OF = "2026-12-07"
CALL_THE_MAP = "Election results: Call the Map, CC BY 4.0"
CIVIC_API = "Some results: civicAPI (civicapi.org), compiled from state and county election offices"


# The tables these tests read; their builds make only these and what feeds them.
READS = ("+story_screen",)


def build_story(work, edit=None) -> dict:
    raw = copy_fixtures(work)
    if edit:
        races = raw / "2026" / "callthemap" / "races.csv"
        races.write_text(edit(races.read_text()))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, work, select=READS)
    assert result.returncode == 0, result.stdout[-3000:]
    for path, body in query(work, "select path, body from story_screen"):
        check_screen(SCREENS["story_screen"], path, body)
    [(body,)] = query(work, "select body from story_screen where path = 'story.json'")
    return json.loads(body)


def flipped(races: str) -> str:
    moved = races.replace("MI-01,MI,House,Michigan 1st District,final,won,,Alex Placeholder,D,",
                          "MI-01,MI,House,Michigan 1st District,final,won,,Alex Placeholder,R,")
    blair = "Blair J. Placeholder,R,7000,70.00,10000,1,2026-11-04T04:00:00Z,2026-11-05T17:16:06Z,"
    return moved.replace(blair + "Placeholder Secretary of State", blair + "civicAPI")


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    return build_story(tmp_path_factory.mktemp("story"))


@pytest.fixture(scope="module")
def flipped_story(tmp_path_factory):
    return build_story(tmp_path_factory.mktemp("flipped"), flipped)


def chamber(story: dict, congress: int, chamber_code: str) -> dict:
    [line] = [c for c in story["congresses"] if (c["congress"], c["chamber"]) == (congress, chamber_code)]
    return line


def figures(line: dict) -> dict:
    return {figure["key"]: figure["value"] for figure in line["figures"]}


def test_both_congresses_carry_every_seat(story):
    assert story["schema"] == "story/2" and "seats_basis" not in story
    counts = {(c["congress"], c["chamber"]): len(c["seats"]) for c in story["congresses"]}
    assert counts == {(119, "H"): 435, (119, "S"): 100, (120, "H"): 435, (120, "S"): 100}


def test_a_won_seat_carries_its_winner_and_both_marks(story):
    [seat] = [s for s in chamber(story, 120, "H")["seats"] if s["seat"] == "MI-01"]
    assert seat == {
        "seat": "MI-01", "party": "Democrat", "caucus": None, "name": "Alex Placeholder",
        "candidate_id": "H6XX01001", "basis": "certified", "money_matched": True,
        "current_mark": "not_clean", "current_years": "2025-2026", "career_mark": "not_clean",
    }


def test_a_seats_figures_change_when_its_party_changes(story, flipped_story):
    before, after = figures(chamber(story, 120, "H")), figures(chamber(flipped_story, 120, "H"))
    assert after["seats:Democrat"] == before["seats:Democrat"] - 1
    assert after["seats:Republican"] == before["seats:Republican"] + 1


def test_the_credit_lines_are_present(story, flipped_story):
    assert [credit["text"] for credit in story["credits"]] == [CALL_THE_MAP]
    assert story["credits"][0]["url"] == "https://www.callthemap.com/results"
    assert [credit["text"] for credit in flipped_story["credits"]] == [CALL_THE_MAP, CIVIC_API]
    assert story["results_as_of"] == "2026-11-20T17:16:06Z"
