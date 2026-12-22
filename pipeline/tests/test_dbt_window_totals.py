"""Window totals: what a member raised inside each clean mark's window, from campaign summaries.

The test world gives four members summary reports in different cycles: a House member whose current
window starts with the 2024 cycle (with a 2020 report that only their career total may count), a
class 3 senator whose current window spans 2022 to 2026 (with a 2016 report for career only), a
member with no summary reports at all, and a member whose reports sit under two FEC IDs.
"""

import json

import pytest
from dbt_runner import build, copy_fixtures, drop_votes, query

pytestmark = pytest.mark.dbt

AS_OF = "2026-12-07"


def member(bioguide: str, name: str, fec: str | list[str], term: dict) -> dict:
    ids = fec if isinstance(fec, list) else [fec]
    return {"id": {"bioguide": bioguide, "fec": ids}, "name": {"official_full": name}, "terms": [term]}


def rep(district: int) -> dict:
    return {"type": "rep", "state": "MI", "district": district, "start": "2025-01-03", "end": "2027-01-03",
            "party": "Democrat"}


def sen(state: str) -> dict:
    return {"type": "sen", "state": state, "class": 3, "start": "2023-01-03", "end": "2029-01-03",
            "party": "Democrat"}


ROSTER = [
    member("T200001", "Window Rep", "H6MI04101", rep(4)),
    member("T200002", "Window Senator", "S2OH00110", sen("OH")),
    member("T200003", "No Summaries", "H6MI05102", rep(5)),
    member("T200004", "Two Ids", ["H6MI12112", "S6MI00112"], rep(12)),
]


def summary_row(candidate_id: str, individual: int, committee: int, party: int, coverage: str) -> str:
    """One weball/webl row, amounts in dollars as filed; total receipts is the four parts' sum."""
    state, district = candidate_id[2:4], candidate_id[4:6] if candidate_id[0] == "H" else "00"
    total = individual + committee + party
    fields = [
        candidate_id, "PLACEHOLDER, NAME", "I", "1", "DEM", str(total), "0", "0", "0", "0", "0",
        "0", "0", "0", "0", "0", "0", str(individual), state, district, "", "", "", "", "",
        str(committee), str(party), coverage, "0", "0",
    ]
    return "|".join(fields)


def append(path, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:
        file.write("\n".join(rows) + "\n")


@pytest.fixture(scope="module")
def totals_world(tmp_path_factory):
    work = tmp_path_factory.mktemp("window_totals")
    raw = copy_fixtures(work)
    drop_votes(raw)
    legislators = raw / "2026" / "legislators"
    (legislators / "legislators-current.json").write_text(json.dumps(ROSTER))
    (legislators / "legislators-historical.json").write_text("[]")
    append(raw / "2020" / "weball" / "weball20.txt", [
        summary_row("H6MI04101", 5000, 0, 0, "12/31/2020"),
    ])
    append(raw / "2016" / "weball" / "weball16.txt", [
        summary_row("S2OH00110", 90000, 0, 0, "12/31/2016"),
    ])
    append(raw / "2022" / "weball" / "weball22.txt", [
        summary_row("S2OH00110", 10000, 0, 0, "12/31/2022"),
    ])
    append(raw / "2024" / "weball" / "weball24.txt", [
        summary_row("H6MI04101", 6000, 2500, 500, "12/31/2024"),
        summary_row("S2OH00110", 20000, 0, 0, "12/31/2024"),
        summary_row("H6MI12112", 2000, 0, 0, "12/31/2024"),
    ])
    append(raw / "2026" / "webl" / "webl26.txt", [
        summary_row("H6MI04101", 2000, 1000, 0, "03/31/2026"),
        summary_row("S2OH00110", 30000, 5000, 5000, "03/31/2026"),
        summary_row("S6MI00112", 1000, 0, 0, "03/31/2026"),
    ])
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, work, select=("+window_totals",))
    assert result.returncode == 0, result.stdout[-3000:]
    return work


COLUMNS = ("years", "individual_cents", "committee_cents", "party_cents", "total_raised_cents")


def totals(world, candidate_id: str, kind: str = "current", congress: int = 119) -> dict:
    [row] = query(
        world,
        f"select {', '.join(COLUMNS)} from window_totals"
        f" where congress = {congress} and candidate_id = '{candidate_id}' and mark_kind = '{kind}'",
    )
    return dict(zip(COLUMNS, row, strict=True))


def test_a_house_members_current_window_starts_with_the_election_that_won_the_term(totals_world):
    current = totals(totals_world, "H6MI04101")
    assert current == {
        "years": "2023-2026", "individual_cents": 800_000, "committee_cents": 350_000,
        "party_cents": 50_000, "total_raised_cents": 1_200_000,
    }


def test_a_house_members_career_window_counts_every_cycle_on_file(totals_world):
    career = totals(totals_world, "H6MI04101", "career")
    assert career["years"] == "career"
    assert career["total_raised_cents"] == 1_700_000


def test_a_senators_current_window_spans_three_cycles(totals_world):
    current = totals(totals_world, "S2OH00110")
    assert current == {
        "years": "2021-2026", "individual_cents": 6_000_000, "committee_cents": 500_000,
        "party_cents": 500_000, "total_raised_cents": 7_000_000,
    }
    assert totals(totals_world, "S2OH00110", "career")["total_raised_cents"] == 16_000_000


def test_a_member_with_no_summaries_still_gets_a_row_of_zeros(totals_world):
    for kind in ("current", "career"):
        row = totals(totals_world, "H6MI05102", kind)
        assert row["total_raised_cents"] == 0
        assert row["individual_cents"] == row["committee_cents"] == row["party_cents"] == 0


def test_reports_under_any_of_a_members_fec_ids_count(totals_world):
    assert totals(totals_world, "H6MI12112")["total_raised_cents"] == 300_000
    assert totals(totals_world, "H6MI12112", "career")["total_raised_cents"] == 300_000


def test_each_member_has_one_total_of_each_kind_per_congress(totals_world):
    assert query(
        totals_world,
        "select count(*) from (select congress, candidate_id, mark_kind from window_totals"
        " group by all having count(*) > 1)",
    ) == [(0,)]
