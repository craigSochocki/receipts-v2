"""Which procedural votes count, worked by hand: the facts model and the generated rule run in order on small tables."""

import re
from pathlib import Path

import duckdb
import pytest

MODELS = Path(__file__).parents[2] / "rules" / "models"
BILL = "119-hr-1"


def scored(
    gates: list[tuple], finals: list[tuple], positions: dict[int, str], leader: tuple[str, str | None] | None = None
) -> list[tuple]:
    """gates: (roll, kind, yes_is, carried); finals: (roll, swipe_kind). Roll n is cast on January n, 2026.
    leader: the dates the member started and stopped being Senate majority leader."""
    con = duckdb.connect()
    con.execute(
        "create table procedural_votes (chamber varchar, congress int, session int, roll_number int,"
        " vote_date date, roll_call_kind varchar, bill_key varchar, yes_is varchar, carried boolean)"
    )
    con.execute(
        "create table roll_call_kinds (chamber varchar, congress int, session int, roll_number int,"
        " vote_date date, bill_key varchar, swipe_kind varchar)"
    )
    con.execute(
        "create table votes (chamber varchar, congress int, session int, roll_number int,"
        " bioguide_id varchar, position varchar)"
    )
    con.execute(
        "create table stg_legislators__senate_majority_leaders (bioguide_id varchar, started_on date, ended_on date)"
    )
    if leader:
        con.execute("insert into stg_legislators__senate_majority_leaders values ('P000001', ?, ?)", list(leader))
    for roll, kind, yes_is, carried in gates:
        con.execute(
            "insert into procedural_votes values ('S', 119, 2, ?, ?, ?, ?, ?, ?)",
            [roll, f"2026-01-{roll:02d}", kind, BILL, yes_is, carried],
        )
    for roll, kind in finals:
        con.execute(
            "insert into roll_call_kinds values ('S', 119, 2, ?, ?, ?, ?)",
            [roll, f"2026-01-{roll:02d}", BILL, kind],
        )
    for roll, position in positions.items():
        con.execute("insert into votes values ('S', 119, 2, ?, 'P000001', ?)", [roll, position])
    for path in ("votes/member_procedural_votes.sql", "factors/scored_procedural_votes.sql"):
        sql = re.sub(r"\{\{\s*ref\('(\w+)'\)\s*\}\}", r"\1", (MODELS / path).read_text())
        con.execute(f"create table {Path(path).stem} as {sql}")
    rows = con.execute("select roll_number, side, weight from scored_procedural_votes order by 1")
    return [(roll, side, float(weight)) for roll, side, weight in rows.fetchall()]


PROCEED = (1, "cloture_proceed", "for", True)
CLOTURE = (2, "cloture_passage", "for", False)


def test_a_senator_who_blocked_a_bill_at_cloture_is_scored_on_that_vote_alone():
    assert scored([PROCEED, CLOTURE], [], {1: "yes", 2: "no"}) == [(2, "against", 0.5)]


def test_a_final_vote_afterward_replaces_every_gate():
    assert scored([PROCEED, CLOTURE], [(3, "passage")], {1: "yes", 2: "yes", 3: "no"}) == []


def test_missing_the_final_vote_leaves_the_last_gate_standing():
    assert scored([CLOTURE], [(3, "passage")], {2: "yes", 3: "not_voting"}) == [(2, "for", 0.5)]


def test_a_final_vote_before_the_gate_does_not_replace_it():
    assert scored([CLOTURE], [(1, "passage")], {1: "yes", 2: "no"}) == [(2, "against", 0.5)]


def test_an_amendment_vote_is_not_a_final_vote_on_the_bill():
    assert scored([CLOTURE], [(3, "amendment")], {2: "no", 3: "yes"}) == [(2, "against", 0.5)]


def test_missing_the_last_gate_leaves_the_one_before():
    assert scored([PROCEED, CLOTURE], [], {1: "yes", 2: "not_voting"}) == [(1, "for", 0.15)]


def test_yes_on_tabling_the_bill_is_against_it_and_counts_only_when_it_carried():
    assert scored([(4, "table_bill", "against", True)], [], {4: "yes"}) == [(4, "against", 0.5)]
    assert scored([(4, "table_bill", "against", False)], [], {4: "yes"}) == []


def test_a_failed_tabling_motion_does_not_replace_an_earlier_gate():
    gates = [CLOTURE, (4, "table_bill", "against", False)]
    assert scored(gates, [], {2: "no", 4: "yes"}) == [(2, "against", 0.5)]


def test_tabling_an_amendment_takes_no_side_and_does_not_count():
    gates = [CLOTURE, (4, "table_amendment", None, True)]
    assert scored(gates, [], {2: "yes", 4: "yes"}) == [(2, "for", 0.5)]


@pytest.mark.parametrize(
    "kind, yes_is, weight",
    [
        ("cloture_proceed", "for", 0.15),
        ("rule", "for", 0.25),
        ("previous_question", "for", 0.25),
        ("recommit", "against", 0.35),
        ("cloture_passage", "for", 0.5),
        ("table_bill", "against", 0.5),
    ],
)
def test_each_gate_weighs_its_tier_and_a_no_takes_the_other_side(kind, yes_is, weight):
    # The tiers and directions as Craig settled them (RRL.md), written out here, not read from the rules.
    other = "against" if yes_is == "for" else "for"
    assert scored([(2, kind, yes_is, True)], [], {2: "yes"}) == [(2, yes_is, weight)]
    assert scored([(2, kind, yes_is, True)], [], {2: "no"}) == [(2, other, weight)]


LEADING = ("2025-01-03", None)


def test_the_majority_leaders_no_on_failed_cloture_is_not_scored_and_leaves_the_gate_before():
    assert scored([CLOTURE], [], {2: "no"}, LEADING) == []
    assert scored([PROCEED, CLOTURE], [], {1: "yes", 2: "no"}, LEADING) == [(1, "for", 0.15)]


def test_the_majority_leaders_other_votes_count_as_anyones():
    assert scored([CLOTURE], [], {2: "yes"}, LEADING) == [(2, "for", 0.5)]
    assert scored([(2, "cloture_passage", "for", True)], [], {2: "no"}, LEADING) == [(2, "against", 0.5)]


def test_a_no_cast_after_leaving_the_post_counts():
    assert scored([CLOTURE], [], {2: "no"}, ("2025-01-03", "2026-01-02")) == [(2, "against", 0.5)]
