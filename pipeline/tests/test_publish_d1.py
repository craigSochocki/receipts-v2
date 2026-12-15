"""The D1 loader against SQLite: changed rows only, the pointer flipped last, the write budget respected.

The rows are placeholder donor blocs and committees, not real filings.
"""

from datetime import date

import pytest

from model.d1 import D1_TABLES, D1Table
from model.published import Committee, DonorBloc
from publish.d1 import (
    Budget,
    Row,
    SqliteD1,
    day_budget,
    hashed,
    literal,
    load_snapshot,
    rows_written_on,
)

TABLES = {"donor_blocs": D1Table(DonorBloc), "committees": D1Table(Committee)}
TODAY = date(2026, 12, 8)


def bloc(committee_id: str, bloc_name: str = "aipac") -> Row:
    return (literal(committee_id), literal(bloc_name), literal("placeholder rule"))


def committee(committee_id: str) -> Row:
    return (literal("H6XX01001"), literal("H"), literal(committee_id), literal("P"), literal(False))


class Archive:
    """Rows per snapshot, as the archive would hold them."""

    def __init__(self) -> None:
        self.snapshots: dict[str, dict[str, list[Row]]] = {}

    def rows_for(self, name: str, table: D1Table, snapshot_id: str) -> list[Row]:
        return self.snapshots[snapshot_id][name]


@pytest.fixture
def d1() -> SqliteD1:
    return SqliteD1(":memory:")


def load(d1, archive, snapshot_id, budget=10_000, today=TODAY) -> tuple[bool, int]:
    spent = Budget(budget)
    sizes = {name: len(rows) for name, rows in archive.snapshots[snapshot_id].items()}
    finished = load_snapshot(d1, snapshot_id, archive.rows_for, sizes, spent, today, TABLES)
    return finished, budget - spent.left


def shown(d1, view: str = "ask_donor_blocs") -> set[str]:
    return {row["donor_committee_id"] for row in d1.query(f"select donor_committee_id from {view}")}


def test_a_second_load_writes_only_what_changed(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {
        "donor_blocs": [bloc("C1"), bloc("C2"), bloc("C3")],
        "committees": [committee("C9")],
    }
    archive.snapshots["2026-12-08"] = {
        "donor_blocs": [bloc("C1"), bloc("C2", "corporate_pac"), bloc("C4")],
        "committees": [committee("C9")],
    }
    assert load(d1, archive, "2026-12-07")[0]
    finished, written = load(d1, archive, "2026-12-08")
    assert finished
    assert shown(d1) == {"C1", "C2", "C4"}
    rows_changed = 2 + 2  # C2 and C3 closed, C2 and C4 inserted
    bookkeeping = 1 + 2 + 2  # the load's number, then each table marked pending and flipped
    assert written == rows_changed + bookkeeping


def test_the_views_show_the_old_snapshot_whole_until_the_pointer_flips(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc("C1"), bloc("C2")], "committees": []}
    archive.snapshots["2026-12-08"] = {"donor_blocs": [bloc("C3"), bloc("C4")], "committees": []}
    load(d1, archive, "2026-12-07")
    # Enough for the second load's number, the pending mark and the closes, not the inserts.
    finished, _ = load(d1, archive, "2026-12-08", budget=1 + 1 + 2 + 1)
    assert not finished
    assert shown(d1) == {"C1", "C2"}
    assert load(d1, archive, "2026-12-08")[0]
    assert shown(d1) == {"C3", "C4"}


def test_a_load_stopped_at_the_budget_is_abandoned_once_a_newer_snapshot_supersedes_it(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc(f"C{n}") for n in range(5)], "committees": []}
    archive.snapshots["2026-12-08"] = {"donor_blocs": [bloc("C9")], "committees": []}
    finished, _ = load(d1, archive, "2026-12-07", budget=4)  # room to start donor_blocs, not finish it
    assert not finished
    assert shown(d1) == set()
    assert load(d1, archive, "2026-12-08")[0]
    [row] = d1.query("select current_load, pending_load from loaded where table_name = 'donor_blocs'")
    assert row["pending_load"] is None
    assert shown(d1) == {"C9"}
    rows = d1.query("select count(*) as n from donor_blocs")
    assert rows[0]["n"] == 1  # the superseded load's rows were never written at all


def test_the_write_allowance_is_the_days_and_shared_by_every_run(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc("C1"), bloc("C2")], "committees": [committee("C9")]}
    archive.snapshots["2026-12-08"] = {"donor_blocs": [bloc("C1"), bloc("C3")], "committees": [committee("C9")]}

    def load_day(snapshot_id: str, budget: Budget) -> bool:
        sizes = {name: len(rows) for name, rows in archive.snapshots[snapshot_id].items()}
        return load_snapshot(d1, snapshot_id, archive.rows_for, sizes, budget, TODAY, TABLES)

    first = day_budget(d1, 10_000, TODAY)
    assert load_day("2026-12-07", first)
    assert rows_written_on(d1, TODAY) == 10_000 - first.left  # the tally is what the run spent, its own writes included

    second = day_budget(d1, 10_000, TODAY)
    assert second.left == first.left  # the day's second run inherits only what the day has left
    assert load_day("2026-12-08", second)
    assert shown(d1) == {"C1", "C3"}
    assert rows_written_on(d1, TODAY) == 10_000 - second.left

    assert day_budget(d1, 10_000, date(2026, 12, 9)).left == 10_000  # a new day starts full


def test_a_day_can_be_spent_to_the_last_row(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc("C1")], "committees": []}
    sizes = {"donor_blocs": 1, "committees": 0}
    # Six writes of work; each spend's tally is one more write, so the day pays twelve in all.
    spent = day_budget(d1, 12, TODAY)
    assert load_snapshot(d1, "2026-12-07", archive.rows_for, sizes, spent, TODAY, TABLES)
    assert spent.left == 0
    assert day_budget(d1, 12, TODAY).left == 0


def test_smallest_tables_load_first_so_they_are_usable_after_the_first_night(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {
        "donor_blocs": [bloc(f"C{n}") for n in range(10)],
        "committees": [committee("C9")],
    }
    load(d1, archive, "2026-12-07", budget=1 + 1 + 1 + 1 + 3)
    assert {row["committee_id"] for row in d1.query("select committee_id from ask_committees")} == {"C9"}
    assert shown(d1) == set()


def test_identical_rows_are_both_kept():
    rows = [bloc("C1"), bloc("C1")]
    assert len(hashed(rows)) == 2


def test_rows_closed_more_than_30_days_ago_are_pruned(d1):
    archive = Archive()
    archive.snapshots["2026-10-01"] = {"donor_blocs": [bloc("C1")], "committees": []}
    archive.snapshots["2026-10-02"] = {"donor_blocs": [bloc("C2")], "committees": []}
    archive.snapshots["2026-12-08"] = {"donor_blocs": [bloc("C2")], "committees": []}
    for snapshot_id in archive.snapshots:
        load(d1, archive, snapshot_id)
    rows = {row["donor_committee_id"] for row in d1.query("select donor_committee_id from donor_blocs")}
    assert rows == {"C2"}


def test_quotes_are_escaped_and_types_written_as_sqlite_reads_them(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc("O'BRIEN PAC")], "committees": [committee("C9")]}
    load(d1, archive, "2026-12-07")
    assert shown(d1) == {"O'BRIEN PAC"}
    [row] = d1.query("select has_other_candidate_ids from ask_committees")
    assert row["has_other_candidate_ids"] == 0


def rules_shown(d1) -> dict[str, str]:
    return {row["donor_committee_id"]: row["rule"] for row in d1.query("select donor_committee_id, rule from ask_donor_blocs")}


def test_a_row_longer_than_a_d1_statement_loads_whole(d1):
    # Like a long CRS bill summary: one row's text is over D1's 100,000-byte statement limit by itself.
    long_rule = "O'Brien’s placeholder rule. " * 5_000
    archive = Archive()
    archive.snapshots["2026-12-07"] = {
        "donor_blocs": [(literal("C1"), literal("aipac"), literal(long_rule)), bloc("C2")],
        "committees": [committee("C9")],
    }
    assert load(d1, archive, "2026-12-07")[0]
    assert rules_shown(d1) == {"C1": long_rule, "C2": "placeholder rule"}


def test_statements_are_kept_under_d1s_limit_in_bytes_not_characters(d1):
    # Each rule is 40 characters but 120 bytes, so characters alone would overfill a statement.
    rule = "’" * 40
    archive = Archive()
    archive.snapshots["2026-12-07"] = {
        "donor_blocs": [(literal(f"C{n}"), literal("aipac"), literal(rule)) for n in range(2_000)],
        "committees": [committee("C9")],
    }
    assert load(d1, archive, "2026-12-07")[0]
    assert len(rules_shown(d1)) == 2_000


def test_literals():
    assert literal(None) == "NULL"
    assert literal(True) == "1"
    assert literal(date(2026, 12, 8)) == "'2026-12-08'"
    with pytest.raises(ValueError):
        literal("a\x00b")


def test_every_published_table_but_single_gifts_is_loaded():
    assert set(D1_TABLES) >= {"seats", "member_marks", "employer_gifts", "contributions"}


def test_a_table_no_longer_published_stops_holding_the_views_back(d1):
    archive = Archive()
    archive.snapshots["2026-12-07"] = {"donor_blocs": [bloc("C1")], "committees": [committee("C9")]}
    archive.snapshots["2026-12-08"] = {"donor_blocs": [bloc("C2")], "committees": [committee("C9")]}
    assert load(d1, archive, "2026-12-07")[0]
    d1.execute("insert into loaded (table_name, schema_hash, current_load) values ('retired', 'x', 0)")
    assert shown(d1) == set()

    assert load(d1, archive, "2026-12-08")[0]
    assert shown(d1) == {"C2"}
    assert {row["table_name"] for row in d1.query("select table_name from loaded")} == set(TABLES)
