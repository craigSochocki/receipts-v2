"""The vote screen files: roll-calls.json holds the counted roll calls once, and each seated member's file lists
their positions on them by roll key. The world seats the fixture votes' members in real states (the fixture roster's
state XX has no seat), keeping the votes."""

import json

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


# The tables these tests read; their builds make only these and what feeds them.
READS = ("+roll_calls_screen", "+member_votes_screens")


def member(bioguide: str, fec: str, term: dict, lis: str | None = None) -> dict:
    ids = {"bioguide": bioguide, "fec": [fec], **({"lis": lis} if lis else {})}
    return {"id": ids, "name": {"official_full": f"Member {bioguide}"}, "terms": [term]}


def term(kind: str, state: str, start: str, end: str, party: str, **place) -> dict:
    return {"type": kind, "state": state, "start": start, "end": end, "party": party, **place}


ROSTER = [
    member("P000001", "H6XX01001", term("rep", "MI", "2025-01-03", "2027-01-03", "Democrat", district=1)),
    member("P000002", "S0XX00011", term("sen", "MI", "2025-01-03", "2031-01-03", "Democrat", **{"class": 1}), "S901"),
    member("P000003", "S0XX00022", term("sen", "MI", "2021-01-03", "2027-01-03", "Republican", **{"class": 2}), "S902"),
    member("P000004", "S0YY00033", term("sen", "FL", "2023-01-03", "2029-01-03", "Democrat", **{"class": 3}), "S903"),
]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    work = tmp_path_factory.mktemp("member_votes")
    raw = copy_fixtures(work)
    (raw / "2026" / "legislators" / "legislators-current.json").write_text(json.dumps(ROSTER))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2026-12-07")
        result = build(raw, work, select=READS)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


def screen(world, path: str) -> dict:
    [(body,)] = query(
        world,
        f"select body from roll_calls_screen where path = '{path}' union all "
        f"select body from member_votes_screens where path = '{path}'",
    )
    return json.loads(body)


def test_roll_calls_json_holds_only_the_counted_roll_calls_with_their_keys(world):
    rolls = screen(world, "roll-calls.json")["roll_calls"]
    assert {line["roll"]: line["swipe_kind"] for line in rolls} == {
        "119-2-H-2": "passage",
        "119-2-H-3": "amendment",
        "119-2-S-1": "passage",
        "119-2-S-3": "amendment",
    }


def test_roll_calls_come_newest_first_and_carry_the_files_totals_and_link(world):
    rolls = screen(world, "roll-calls.json")["roll_calls"]
    assert rolls[0]["roll"] == "119-2-S-3"
    [house_passage] = [line for line in rolls if line["roll"] == "119-2-H-2"]
    assert (house_passage["bill_key"], house_passage["yea"], house_passage["nay"]) == ("119-hr-9999", 1, 1)
    assert house_passage["source_url"] == "https://clerk.house.gov/evs/2026/roll002.xml"


def test_each_roll_call_splits_the_members_positions_by_party(world):
    for line in screen(world, "roll-calls.json")["roll_calls"]:
        assert line["by_party"], line["roll"]
        assert all(party["yea"] + party["nay"] + party["present"] + party["not_voting"] > 0 for party in line["by_party"])


def test_a_representatives_file_lists_their_positions_newest_first(world):
    file = screen(world, "member-votes/H6XX01001.json")
    assert file["bioguide_id"] == "P000001"
    assert file["votes"] == [
        {"roll": "119-2-H-3", "position": "no"},
        {"roll": "119-2-H-2", "position": "no"},
    ]


def test_a_senators_file_is_found_through_the_lis_id_not_the_name(world):
    file = screen(world, "member-votes/S0XX00011.json")
    assert file["votes"] == [
        {"roll": "119-2-S-3", "position": "yes"},
        {"roll": "119-2-S-1", "position": "yes"},
    ]
    assert file["filed_thru"] == "2026-01-09"


def test_a_vote_not_cast_reads_not_voting(world):
    file = screen(world, "member-votes/S0XX00022.json")
    assert {"roll": "119-2-S-3", "position": "not_voting"} in file["votes"]


def test_a_member_with_no_counted_vote_in_the_window_gets_an_empty_list(tmp_path):
    raw = copy_fixtures(tmp_path)
    roster = ROSTER + [member("P000010", "H6XX01010", term("rep", "MI", "2025-01-03", "2027-01-03", "Democrat", district=2))]
    (raw / "2026" / "legislators" / "legislators-current.json").write_text(json.dumps(roster))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2026-12-07")
        assert build(raw, tmp_path / "work", select=READS).returncode == 0
    file = screen(tmp_path / "work", "member-votes/H6XX01010.json")
    assert file["votes"] == [] and file["filed_thru"] is None


def test_member_files_leave_out_roll_calls_the_swipe_rule_does_not_count(world):
    # The fixture world holds two uncounted roll calls with positions filed: the House's Call of the House
    # (119-2-H-1) and the Senate's nomination (119-2-S-2). Since votes published whole (step 3) those
    # positions are in the votes table; this screen still shows counted roll calls only.
    for path in ("member-votes/H6XX01001.json", "member-votes/S0XX00011.json"):
        rolls = [line["roll"] for line in screen(world, path)["votes"]]
        assert "119-2-H-1" not in rolls and "119-2-S-2" not in rolls
