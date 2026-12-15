import json

import duckdb
import pytest

from publish.diff import diff_tables, report
from publish.store import LocalStore


def parquet(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    values = ", ".join(f"('{name}', {amount})" for name, amount in rows)
    duckdb.sql(f"copy (select * from (values {values}) t(name, amount)) to '{path}' (format parquet)")


@pytest.fixture
def two_tables(monkeypatch):
    monkeypatch.setattr("publish.diff.PUBLISHED", {"gifts": object, "donors": object})


def test_a_table_whose_rows_changed_counts_rows_added_and_removed(tmp_path, two_tables):
    store = LocalStore(tmp_path / "bucket")
    store.put("latest.json", json.dumps({"snapshot": "2026-12-15"}).encode(), "application/json")
    parquet(tmp_path / "bucket/archive/2026-12-15/gifts.parquet", [("a", 1), ("b", 2), ("b", 2)])
    parquet(tmp_path / "bucket/archive/2026-12-15/donors.parquet", [("a", 1)])
    parquet(tmp_path / "out/gifts.parquet", [("a", 1), ("b", 2), ("c", 3)])
    parquet(tmp_path / "out/donors.parquet", [("a", 1)])

    gifts, donors = diff_tables(store, "2026-12-15", tmp_path / "out")

    assert (gifts.before, gifts.after, gifts.added, gifts.removed) == (3, 3, 1, 1)
    assert not donors.changed
    text = report("2026-12-15", [gifts, donors], "")
    assert "| gifts | 3 | 3 | 1 | 1 |" in text
    assert "donors" not in text
    assert "1 other tables unchanged." in text


def test_a_table_the_snapshot_lacks_is_reported_as_new(tmp_path, two_tables):
    store = LocalStore(tmp_path / "bucket")
    parquet(tmp_path / "bucket/archive/2026-12-15/donors.parquet", [("a", 1)])
    parquet(tmp_path / "out/gifts.parquet", [("a", 1)])
    parquet(tmp_path / "out/donors.parquet", [("a", 1)])

    gifts, _ = diff_tables(store, "2026-12-15", tmp_path / "out")

    assert "| gifts | new | 1 | 0 | 0 |" in report("2026-12-15", [gifts], "")


def test_a_run_with_nothing_changed_says_so_in_one_line(tmp_path, two_tables):
    store = LocalStore(tmp_path / "bucket")
    for table in ("gifts", "donors"):
        parquet(tmp_path / f"bucket/archive/2026-12-15/{table}.parquet", [("a", 1)])
        parquet(tmp_path / f"out/{table}.parquet", [("a", 1)])

    text = report("2026-12-15", diff_tables(store, "2026-12-15", tmp_path / "out"), "")

    assert "All 2 published tables are unchanged." in text
