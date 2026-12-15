"""How a dry run's published tables differ from the latest published snapshot, as a short Markdown report.

    python3 -m publish.diff --store r2 [--out-dir pipeline/.build/published]

Each changed table gets a line with its rows before and after and the rows added and removed, counted
row by row. Unchanged tables are counted, not listed. Read only: nothing is written to the store.
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from model.published import PUBLISHED
from publish.__main__ import archived_table
from publish.store import LATEST, ObjectStore, open_store


@dataclass(frozen=True)
class TableDiff:
    table: str
    before: int | None  # None: the latest snapshot has no copy of this table
    after: int
    added: int
    removed: int

    @property
    def changed(self) -> bool:
        return self.before is None or self.added > 0 or self.removed > 0


def latest_snapshot(store: ObjectStore) -> str | None:
    latest = store.get(LATEST)
    return json.loads(latest)["snapshot"] if latest else None


def diff_tables(store: ObjectStore, snapshot_id: str, out_dir: Path) -> list[TableDiff]:
    diffs = []
    connection = duckdb.connect()
    with TemporaryDirectory() as work:
        for table in PUBLISHED:
            # Read as the archive stores it, so an empty table compares as empty.
            after = archived_table(out_dir / f"{table}.parquet", Path(work))
            before = Path(work) / "before" / f"{table}.parquet"
            if store.get_file(f"archive/{snapshot_id}/{table}.parquet", before):
                diffs.append(compare(connection, table, before, after))
            else:
                diffs.append(TableDiff(table, None, count(connection, after), 0, 0))
    return diffs


def compare(connection: duckdb.DuckDBPyConnection, table: str, before: Path, after: Path) -> TableDiff:
    def rows(query: str) -> int:
        return single_number(connection.execute(query, [str(before), str(after)]))

    return TableDiff(
        table,
        before=count(connection, before),
        after=count(connection, after),
        added=rows("select count(*) from (from read_parquet($2) except all from read_parquet($1))"),
        removed=rows("select count(*) from (from read_parquet($1) except all from read_parquet($2))"),
    )


def count(connection: duckdb.DuckDBPyConnection, path: Path) -> int:
    return single_number(connection.execute("select count(*) from read_parquet(?)", [str(path)]))


def single_number(result: duckdb.DuckDBPyConnection) -> int:
    row = result.fetchone()
    if row is None:
        raise ValueError("count query returned no row")
    return int(row[0])


def report(snapshot_id: str, diffs: list[TableDiff], fetched: str) -> str:
    changed = [diff for diff in diffs if diff.changed]
    source = f"fetched {fetched} over last night's downloads" if fetched else "built from last night's downloads"
    lines = [
        "<!-- data-diff -->",
        f"**Data diff** against published snapshot {snapshot_id} ({source}).",
        "",
    ]
    if not changed:
        lines.append(f"All {len(diffs)} published tables are unchanged.")
        return "\n".join(lines) + "\n"
    lines += ["| Table | Before | After | Added | Removed |", "|---|--:|--:|--:|--:|"]
    for diff in changed:
        before = "new" if diff.before is None else f"{diff.before:,}"
        lines.append(f"| {diff.table} | {before} | {diff.after:,} | {diff.added:,} | {diff.removed:,} |")
    lines += ["", f"{len(diffs) - len(changed)} other tables unchanged."]
    if fetched:
        lines.append("Fresh downloads change rows too, so not every change here is the PR's.")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--store", required=True, help="r2 or local:<dir>, read only")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(os.environ.get("RECEIPTS_OUT_DIR", "pipeline/.build/published")),
    )
    parser.add_argument("--fetched", default="", help="the sources this run fetched, if any")
    args = parser.parse_args()
    store = open_store(args.store)
    snapshot_id = latest_snapshot(store)
    if snapshot_id is None:
        sys.exit("no published snapshot to compare against")
    sys.stdout.write(report(snapshot_id, diff_tables(store, snapshot_id, args.out_dir), args.fetched))


if __name__ == "__main__":
    main()
