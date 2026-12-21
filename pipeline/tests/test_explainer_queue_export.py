"""The explainer queue's events move from D1 into rules/queue/record.csv once, after settling."""

import csv
from datetime import UTC, datetime

from exporters.explainer_queue import COLUMNS, RECORD, copy, mark, read_record, write_record
from publish.d1 import SqliteD1

# The table as explainers/queue.py and site/functions/api/review/queue.ts create it.
SCHEMA = (
    "CREATE TABLE explainer_queue_events (id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL,"
    " item_kind TEXT NOT NULL, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, event TEXT NOT NULL,"
    " reason TEXT, at TEXT NOT NULL, copied_at TEXT)"
)
NOW = datetime(2026, 12, 21, 11, 30, tzinfo=UTC)
HASH = "a" * 64
ITEM = "plain_english:119-hr-7744:abcdef12"


def d1_with(tmp_path, *events):
    d1 = SqliteD1(str(tmp_path / "d1.sqlite"))
    d1.execute(SCHEMA)
    for event, reason, at in events:
        d1.execute(
            "insert into explainer_queue_events (item_id, item_kind, bill_key, source_hash, event, reason, at)"
            " values (?, 'held', '119-hr-7744', ?, ?, ?, ?)",
            [ITEM, HASH, event, reason, at],
        )
    return d1


def record_at(tmp_path, rows=()):
    path = tmp_path / "record.csv"
    write_record(path, list(rows))
    return path


def test_record_columns_match_the_committed_record_header():
    with RECORD.open(newline="") as file:
        assert next(csv.reader(file)) == COLUMNS


def test_copies_settled_events_and_marks_them_copied(tmp_path):
    d1 = d1_with(
        tmp_path,
        ("filed", None, "2026-12-21T07:00:00.000Z"),
        ("rejected", "Keep it to the tax-credit point only.", "2026-12-21T11:00:00.000Z"),
        ("regenerating", None, "2026-12-21T11:29:50.000Z"),  # still inside the settled window
    )
    record, ids = record_at(tmp_path), tmp_path / "ids.txt"

    assert copy(d1, record, ids, NOW, dry_run=False) == 2
    assert read_record(record) == [
        {"absorbed_on": "2026-12-21T07:00:00.000Z", "item_id": ITEM, "item_kind": "held",
         "bill_key": "119-hr-7744", "source_hash": HASH, "event": "filed", "reason": ""},
        {"absorbed_on": "2026-12-21T11:00:00.000Z", "item_id": ITEM, "item_kind": "held",
         "bill_key": "119-hr-7744", "source_hash": HASH, "event": "rejected",
         "reason": "Keep it to the tax-credit point only."},
    ]
    assert mark(d1, ids, NOW) == 2
    assert copy(d1, record, tmp_path / "again.txt", NOW, dry_run=False) == 0


def test_a_failed_mark_recopies_without_duplicating_the_record(tmp_path):
    d1 = d1_with(tmp_path, ("filed", None, "2026-12-21T07:00:00.000Z"))
    record, ids = record_at(tmp_path), tmp_path / "ids.txt"

    assert copy(d1, record, ids, NOW, dry_run=False) == 1
    before = record.read_text()
    # The commit landed but mark never ran: the event is still uncopied in D1.
    assert copy(d1, record, ids, NOW, dry_run=False) == 1
    assert record.read_text() == before
    assert mark(d1, ids, NOW) == 1
    assert copy(d1, record, tmp_path / "again.txt", NOW, dry_run=False) == 0


def test_copy_appends_to_the_existing_record_in_event_order(tmp_path):
    earlier = {"absorbed_on": "2026-12-20T07:00:00.000Z", "item_id": ITEM, "item_kind": "held",
               "bill_key": "119-hr-7744", "source_hash": HASH, "event": "filed", "reason": ""}
    d1 = d1_with(tmp_path, ("approved", None, "2026-12-21T07:00:00.000Z"))
    record = record_at(tmp_path, [earlier])

    assert copy(d1, record, tmp_path / "ids.txt", NOW, dry_run=False) == 1
    rows = read_record(record)
    assert [row["event"] for row in rows] == ["filed", "approved"]
    assert rows[0] == earlier


def test_dry_run_and_a_missing_table_write_nothing(tmp_path):
    record = tmp_path / "record.csv"
    empty = SqliteD1(str(tmp_path / "empty.sqlite"))
    assert copy(empty, record, tmp_path / "ids.txt", NOW, dry_run=False) == 0
    assert not record.exists()
    d1 = d1_with(tmp_path, ("filed", None, "2026-12-21T07:00:00.000Z"))
    assert copy(d1, record, tmp_path / "ids.txt", NOW, dry_run=True) == 1
    assert not record.exists()
    assert not (tmp_path / "ids.txt").exists()
