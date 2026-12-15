"""Seats per Congress: the 119th from the roster, the 120th from Call the Map's winners until January 3.

The test world (placeholder members, real states) holds the cases that move a seat: Florida's appointee
whose special election winner was sworn in before January 3, a House seat left vacant, Louisiana's 5th
going to a runoff, Michigan's House and Senate winners, and a delegate, who is left out.
"""

import json

import pytest
from dbt_runner import build, copy_fixtures, drop_votes, query

pytestmark = pytest.mark.dbt

AS_OF = "2026-12-07"


# The tables these tests read and the checks they expect to fail; their builds make only these and what feeds them.
READS = ("+seats", "+clean_marks", "+assert_seat_counts")


def member(bioguide: str, name: str, fec: list[str], *terms: dict) -> dict:
    return {"id": {"bioguide": bioguide, "fec": fec}, "name": {"official_full": name}, "terms": list(terms)}


def sen(state: str, senate_class: int, start: str, end: str, party: str, **extra) -> dict:
    return {"type": "sen", "state": state, "class": senate_class, "start": start, "end": end, "party": party, **extra}


def rep(state: str, district: int, start: str, end: str, party: str) -> dict:
    return {"type": "rep", "state": state, "district": district, "start": start, "end": end, "party": party}


CURRENT = [
    member("T000001", "Florida Appointee", ["S6FL00001"],
           sen("FL", 3, "2025-01-21", "2026-11-03", "Republican", how="appointment", **{"end-type": "special-election"}),
           sen("FL", 3, "2026-11-04", "2029-01-03", "Republican", how="special-election")),
    member("T000002", "Florida Senior", ["S8FL00002"], sen("FL", 1, "2025-01-03", "2031-01-03", "Republican")),
    member("T000003", "Michigan Retiring", ["S8MI00003"], sen("MI", 2, "2021-01-03", "2027-01-03", "Democrat")),
    member("T000004", "Michigan Staying", ["S2MI00004"], sen("MI", 1, "2025-01-03", "2031-01-03", "Democrat")),
    member("T000005", "Michigan First", ["H6XX01001"], rep("MI", 1, "2025-01-03", "2027-01-03", "Democrat")),
    member("T000006", "Louisiana Fifth", ["H4LA05006"], rep("LA", 5, "2025-01-03", "2027-01-03", "Republican")),
    member("T000007", "Capital Delegate", ["H0DC00007"], rep("DC", 0, "2025-01-03", "2027-01-03", "Democrat")),
]
HISTORICAL = [
    member("T000008", "Florida Departed", ["S0FL00008"], sen("FL", 3, "2023-01-03", "2025-01-20", "Republican")),
    member("T000009", "Michigan Departed", ["H2MI02009"], rep("MI", 2, "2025-01-03", "2026-03-01", "Republican")),
]
RUNOFF = "runoff December 12"
LA_05 = [
    f"LA-05,LA,House,Louisiana 5th District,counting,not_final,{RUNOFF},{name},R,{votes},50.00,20000,1,,"
    "2026-11-05T17:16:06Z,Placeholder Secretary of State,https://example.org/placeholder-results,"
    "2026-11-24T22:24:41Z,https://www.callthemap.com/results/offices/la-05"
    for name, votes in (("Runoff One", 10000), ("Runoff Two", 10000))
]


@pytest.fixture(scope="module")
def seats_world(tmp_path_factory):
    work = tmp_path_factory.mktemp("seats")
    raw = copy_fixtures(work)
    drop_votes(raw)
    legislators = raw / "2026" / "legislators"
    (legislators / "legislators-current.json").write_text(json.dumps(CURRENT))
    (legislators / "legislators-historical.json").write_text(json.dumps(HISTORICAL))
    with (raw / "2026" / "callthemap" / "races.csv").open("a") as races:
        races.write("\n".join(LA_05) + "\n")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, work, select=READS)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


def seat(world, congress: int, chamber: str, state: str, place: str) -> tuple:
    column = "district" if chamber == "H" else "cast(senate_class as varchar)"
    [row] = query(
        world,
        "select bioguide_id, candidate_id, name, party, basis, reason, race_id from seats"
        f" where congress = {congress} and chamber = '{chamber}' and state = '{state}' and {column} = '{place}'",
    )
    return row


def test_each_congress_has_435_house_seats_and_two_senators_per_state(seats_world):
    counts = query(seats_world, "select congress, chamber, count(*) from seats group by all order by all")
    assert counts == [(119, "H", 435), (119, "S", 100), (120, "H", 435), (120, "S", 100)]
    per_state = query(
        seats_world,
        "select distinct count(*) from seats where chamber = 'S' group by congress, state",
    )
    assert per_state == [(2,)]


def test_floridas_appointee_holds_the_119th_seat_and_the_special_winner_the_120th(seats_world):
    assert seat(seats_world, 119, "S", "FL", "3")[:5] == (
        "T000001", "S6FL00001", "Florida Appointee", "Republican", "sworn"
    )
    assert seat(seats_world, 120, "S", "FL", "3")[4] == "carried_over"
    assert seat(seats_world, 120, "S", "FL", "1")[:5] == (
        "T000002", "S8FL00002", "Florida Senior", "Republican", "carried_over"
    )


def test_a_senator_whose_term_ends_leaves_the_seat_to_the_states_winner(seats_world):
    winner = seat(seats_world, 120, "S", "MI", "2")
    assert (winner[4], winner[6]) == ("certified", "SEN-MI")
    assert seat(seats_world, 120, "S", "MI", "1")[0] == "T000004"


def test_a_house_winner_takes_the_120th_seat_with_its_call(seats_world):
    assert seat(seats_world, 120, "H", "MI", "01") == (
        "T000005", "H6XX01001", "Alex Placeholder", "Democrat", "certified", None, "MI-01"
    )


def test_louisianas_fifth_is_not_decided_until_its_runoff(seats_world):
    assert seat(seats_world, 120, "H", "LA", "05")[4:] == ("not_decided", RUNOFF, "LA-05")
    assert seat(seats_world, 119, "H", "LA", "05")[0] == "T000006"


def test_a_seat_left_empty_in_the_119th_is_vacant(seats_world):
    assert seat(seats_world, 119, "H", "MI", "02") == (None, None, None, None, "vacant", None, None)


def test_a_seat_with_no_race_yet_is_not_decided(seats_world):
    assert seat(seats_world, 120, "H", "TX", "01")[4] == "not_decided"


def test_delegates_are_left_out(seats_world):
    assert query(seats_world, "select count(*) from seats where state = 'DC'") == [(0,)]


def test_a_member_serving_in_a_seat_the_grid_lacks_blocks_the_publish(tmp_path):
    raw = copy_fixtures(tmp_path)
    drop_votes(raw)
    legislators = raw / "2026" / "legislators"
    michigan_14th = member("T000010", "Michigan Fourteenth", ["H6MI14010"],
                           rep("MI", 14, "2025-01-03", "2027-01-03", "Democrat"))
    (legislators / "legislators-current.json").write_text(json.dumps([*CURRENT, michigan_14th]))
    (legislators / "legislators-historical.json").write_text(json.dumps(HISTORICAL))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, tmp_path, select=READS)
    assert result.returncode != 0
    assert "assert_seat_counts" in result.stdout


# January 3 (choice 2): the roster lists the 120th's members and the seats switch to it with no code change.
SWORN_IN_CURRENT = [
    CURRENT[0], CURRENT[1], CURRENT[3],
    member("T000005", "Michigan First", ["H6XX01001"],
           rep("MI", 1, "2025-01-03", "2027-01-03", "Democrat"), rep("MI", 1, "2027-01-03", "2029-01-03", "Democrat")),
    member("T000011", "Michigan Newcomer", ["S6MI00011"], sen("MI", 2, "2027-01-03", "2033-01-03", "Democrat")),
]
SWORN_IN_HISTORICAL = [*HISTORICAL, CURRENT[2], CURRENT[4], CURRENT[5]]


@pytest.fixture(scope="module")
def sworn_in_world(tmp_path_factory):
    work = tmp_path_factory.mktemp("sworn_in")
    raw = copy_fixtures(work)
    drop_votes(raw)
    legislators = raw / "2026" / "legislators"
    (legislators / "legislators-current.json").write_text(json.dumps(SWORN_IN_CURRENT))
    (legislators / "legislators-historical.json").write_text(json.dumps(SWORN_IN_HISTORICAL))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2027-01-04")
        result = build(raw, work, select=READS)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


def test_on_january_3_the_120th_seats_come_from_the_sworn_roster(sworn_in_world):
    assert seat(sworn_in_world, 120, "H", "MI", "01")[:5] == (
        "T000005", "H6XX01001", "Michigan First", "Democrat", "sworn"
    )
    assert seat(sworn_in_world, 120, "S", "MI", "2")[:5] == (
        "T000011", "S6MI00011", "Michigan Newcomer", "Democrat", "sworn"
    )
    assert seat(sworn_in_world, 120, "S", "FL", "1")[4] == "sworn"
    assert seat(sworn_in_world, 120, "H", "LA", "05")[4] == "vacant"
    assert query(sworn_in_world, "select distinct basis from seats where congress = 120 order by 1") == [
        ("sworn",), ("vacant",)
    ]


def test_on_january_3_the_119th_keeps_who_served_on_its_last_day(sworn_in_world):
    assert seat(sworn_in_world, 119, "S", "MI", "2")[:2] == ("T000003", "S8MI00003")
    assert seat(sworn_in_world, 119, "H", "LA", "05")[0] == "T000006"
    assert seat(sworn_in_world, 119, "S", "FL", "3")[0] == "T000001"


def test_on_january_3_the_120th_members_are_judged_from_the_election_that_won_their_term(sworn_in_world):
    marks = query(
        sworn_in_world,
        "select mark_kind, years from clean_marks where congress = 120 and candidate_id = 'H6XX01001' order by 1",
    )
    assert marks == [("career", "career"), ("current", "2025-2026")]
