"""Saved review calls move from D1 into the decisions seed once, after their undo window."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from exporters.review_calls import COLUMNS, SEED, copy, mark, read_seed, write_seed
from publish.d1 import SqliteD1

# The table as site/functions/api/review/calls.ts creates it.
SCHEMA = (
    "CREATE TABLE review_calls (id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL,"
    " item_kind TEXT NOT NULL, proposed_bill_key TEXT NOT NULL DEFAULT '', proposed_side TEXT NOT NULL DEFAULT '',"
    " match_type TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '', decided_on TEXT NOT NULL,"
    " decided_at TEXT NOT NULL, copied_at TEXT)"
)
NOW = datetime(2026, 12, 15, 11, 30, tzinfo=UTC)


def d1_with(tmp_path, *calls):
    d1 = SqliteD1(str(tmp_path / "d1.sqlite"))
    d1.execute(SCHEMA)
    for item_id, decision, reason, decided_at in calls:
        d1.execute(
            "insert into review_calls (item_id, item_kind, proposed_side, match_type, decision, reason, decided_on,"
            " decided_at) values (?, 'statement', 'for', 'no_bill_named', ?, ?, '2026-12-15', ?)",
            [item_id, decision, reason, decided_at],
        )
    return d1


def seed_at(tmp_path, rows=()):
    path = tmp_path / "review_decisions.csv"
    write_seed(path, list(rows))
    return path


def test_export_matches_the_site_decision_and_committed_seed_header(tmp_path):
    expected = json.loads((Path(__file__).parent / "fixtures" / "review_decision.json").read_text())
    with SEED.open(newline="") as file:
        assert next(csv.reader(file)) == list(expected) == COLUMNS

    d1 = d1_with(tmp_path)
    d1.execute(
        "insert into review_calls (item_id, item_kind, proposed_bill_key, proposed_side, match_type,"
        " decision, reason, decided_on, decided_at) values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [*expected.values(), "2026-12-15T04:30:00.000Z"],
    )
    seed = seed_at(tmp_path)
    assert copy(d1, seed, tmp_path / "ids.txt", NOW, dry_run=False) == 1
    assert read_seed(seed) == [expected]


def test_copies_settled_calls_and_skips_one_still_undoable(tmp_path):
    d1 = d1_with(
        tmp_path,
        ("statement:placeholder-1", "approved", "", "2026-12-15T11:00:00.000Z"),
        ("statement:placeholder-2", "rejected", 'Says "maybe", not a vote.', "2026-12-15T11:29:50.000Z"),
    )
    seed, ids = seed_at(tmp_path), tmp_path / "ids.txt"

    assert copy(d1, seed, ids, NOW, dry_run=False) == 1
    [row] = read_seed(seed)
    assert row == {
        "item_id": "statement:placeholder-1", "item_kind": "statement", "proposed_bill_key": "",
        "proposed_side": "for", "match_type": "no_bill_named", "decision": "approved", "reason": "",
        "decided_on": "2026-12-15",
    }
    assert mark(d1, ids, NOW) == 1
    assert copy(d1, seed, tmp_path / "again.txt", NOW, dry_run=False) == 0


def test_a_new_call_replaces_the_seed_row_for_the_same_proposal(tmp_path):
    earlier = {name: "" for name in COLUMNS} | {
        "item_id": "statement:placeholder-1", "item_kind": "statement", "proposed_side": "for",
        "match_type": "no_bill_named", "decision": "approved", "reason": "First look.", "decided_on": "2026-12-10",
    }
    d1 = d1_with(tmp_path, ("statement:placeholder-1", "rejected", "Too vague.", "2026-12-15T11:00:00.000Z"))
    seed = seed_at(tmp_path, [earlier])

    copy(d1, seed, tmp_path / "ids.txt", NOW, dry_run=False)
    [row] = read_seed(seed)
    assert (row["decision"], row["reason"]) == ("rejected", "Too vague.")
    assert 'Too vague.' in seed.read_text()


def test_dry_run_and_a_missing_table_write_nothing(tmp_path):
    seed = seed_at(tmp_path)
    before = seed.read_text()
    empty = SqliteD1(str(tmp_path / "empty.sqlite"))
    assert copy(empty, seed, tmp_path / "ids.txt", NOW, dry_run=False) == 0
    d1 = d1_with(tmp_path, ("statement:placeholder-1", "approved", "", "2026-12-15T11:00:00.000Z"))
    assert copy(d1, seed, tmp_path / "ids.txt", NOW, dry_run=True) == 1
    assert seed.read_text() == before
    assert not (tmp_path / "ids.txt").exists()
