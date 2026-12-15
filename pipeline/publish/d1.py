"""Bring D1 up to a snapshot, writing only rows that changed (live-layer plan choices 3 to 5).

Each table is diffed against the rows valid at the load in progress: rows the snapshot has and D1 lacks are
inserted with valid_from set to that load, and rows D1 has and the snapshot lacks get valid_to set to it. The
table's pointer (loaded.current_load) moves last, and the ask_ views show the oldest load every table has
finished, so they show the old snapshot whole until the last table flips. A run stops before the day's write
allowance and the next run resumes the load it started, unless a newer snapshot has superseded it: the
unfinished load is then abandoned and its rows are left for the newer load's diff to settle. The allowance
is the day's, not the run's: every run tallies its writes in D1 as it goes (the write_days table), so the
day's runs share the one allowance and a run that finds it spent leaves the load for the next day. Tables go
smallest first, so on the very first load the small ones are usable after the first night.

D1 is only a copy: nothing here reads D1 to build a figure, and every table can be dropped and reloaded from
the archive.
"""

import hashlib
import json
import logging
import os
import sqlite3
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from model.d1 import BOOKKEEPING, D1_TABLES, D1Table, columns, create_table, schema_sql

if TYPE_CHECKING:  # the store needs boto3, which the loader's own tests don't
    from publish.store import ObjectStore

# Workers Paid includes 50 million written rows a month (Craig subscribed Dec 9, 2026). Two million a
# day lets a big load finish in a night or two; an ordinary night's incremental load is a small
# fraction of it, and the day's runs share the one budget.
DAILY_WRITE_BUDGET = 2_000_000
KEPT_DAYS = 30  # closed rows stay this long, so a share can be rerun on the snapshot it was made on
D1_STATEMENT_BYTES = 100_000  # D1 refuses a statement longer than this, counted in UTF-8 bytes
STATEMENT_BYTES = 90_000  # what a multi-row insert fills to, leaving room for the head
HASHES_PER_UPDATE = 1_000
HASH_PAGE = 20_000

Row = tuple[str, ...]  # one row as SQL literals, in the table's column order
Statement = tuple[str, tuple[object, ...], int]  # SQL, its bound values, the rows it writes


class D1(Protocol):
    def query(self, sql: str, params: Sequence[object] = ()) -> list[dict]: ...

    def execute(self, sql: str, params: Sequence[object] = ()) -> int:
        """Run one or more statements, or one statement with bound values; return the rows written."""
        ...


class WriteLimitReached(RuntimeError):
    pass


class CloudflareD1:
    """D1's REST API with a token scoped to D1 edit on this account."""

    def __init__(self, account_id: str, database_id: str, token: str) -> None:
        self.url = (
            f"https://api.cloudflare.com/client/v4/accounts/{account_id}/d1/database/{database_id}/query"
        )
        self.token = token

    def _post(self, sql: str, params: Sequence[object]) -> list[dict]:
        body = json.dumps({"sql": sql, "params": list(params)}).encode()
        request = urllib.request.Request(
            self.url,
            data=body,
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            message = error.read().decode(errors="replace")
            if "daily row write limit" in message:
                raise WriteLimitReached(message) from error
            raise RuntimeError(f"D1 answered {error.code}: {message[:500]}") from error
        if not payload.get("success"):
            raise RuntimeError(f"D1 refused the query: {payload.get('errors')}")
        return payload["result"]

    def query(self, sql: str, params: Sequence[object] = ()) -> list[dict]:
        [result] = self._post(sql, params)
        return result["results"]

    def execute(self, sql: str, params: Sequence[object] = ()) -> int:
        return sum(result["meta"].get("rows_written", 0) for result in self._post(sql, params))


class SqliteD1:
    """The same SQL on a local SQLite file, for tests and dry runs, with D1's statement length limit."""

    def __init__(self, path: str) -> None:
        self.connection = sqlite3.connect(path, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.connection.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, D1_STATEMENT_BYTES)

    def query(self, sql: str, params: Sequence[object] = ()) -> list[dict]:
        return [dict(row) for row in self.connection.execute(sql, tuple(params))]

    def execute(self, sql: str, params: Sequence[object] = ()) -> int:
        before = self.connection.total_changes
        if params:
            self.connection.execute(sql, tuple(params))
        else:
            self.connection.executescript(sql)
        return self.connection.total_changes - before


def open_d1(spec: str) -> D1:
    if spec.startswith("sqlite:"):
        return SqliteD1(spec.removeprefix("sqlite:"))
    if spec != "cloudflare":
        raise SystemExit(f"--d1 must be cloudflare or sqlite:<path>, not {spec}")
    names = ("CLOUDFLARE_ACCOUNT_ID", "D1_DATABASE_ID", "CLOUDFLARE_API_TOKEN")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"--d1 cloudflare needs {', '.join(missing)} set")
    return CloudflareD1(*(os.environ[name] for name in names))


def literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (float, Decimal)):
        return str(value)
    if isinstance(value, (date, datetime)):
        return f"'{value.isoformat()}'"
    if isinstance(value, str):
        if "\x00" in value:
            raise ValueError("a NUL character can't be written to D1")
        return "'" + value.replace("'", "''") + "'"
    raise TypeError(f"no SQL literal for {type(value).__name__}")


def hashed(rows: Iterable[Row]) -> dict[str, Row]:
    """Each row by its content hash. Identical rows are told apart by their place among their twins."""
    seen: Counter[Row] = Counter()
    by_hash = {}
    for row in rows:
        seen[row] += 1
        key = "\x1f".join(row) + f"\x1e{seen[row]}"
        by_hash[hashlib.sha256(key.encode()).hexdigest()[:32]] = row
    return by_hash


def schema_hash(name: str, table: D1Table) -> str:
    return hashlib.sha256(create_table(name, table.row).encode()).hexdigest()[:16]


@dataclass
class Budget:
    left: int
    record: Callable[[int], int] | None = None  # tally a spend in D1; returns the tally's own write count

    def allows(self, rows: int) -> bool:
        return rows <= self.left

    def spend(self, rows: int) -> None:
        self.left -= rows
        if self.record is not None:
            self.left -= self.record(rows)


def rows_written_on(d1: D1, day: date) -> int:
    found = d1.query("select rows_written from write_days where day = ?", [day.isoformat()])
    return int(found[0]["rows_written"]) if found else 0


def day_budget(d1: D1, budget: int, today: date) -> Budget:
    """The day's allowance minus what the day's earlier runs already wrote, tallying each new spend.

    The tally is kept in D1 itself, so it survives across runs and runners. The tally's own upsert is a
    write too: it is counted in the day's total and charged to the budget that caused it.
    """
    d1.execute(BOOKKEEPING)

    def record(rows: int) -> int:
        return d1.execute(
            "insert into write_days (day, rows_written) values"
            f" ({literal(today.isoformat())}, {rows + 1})"
            " on conflict (day) do update set rows_written = rows_written + excluded.rows_written;"
        )

    return Budget(max(budget - rows_written_on(d1, today), 0), record)


class OutOfBudget(Exception):
    pass


def load_number(d1: D1, snapshot_id: str, budget: Budget) -> int:
    found = d1.query("select load from loads where snapshot_id = ?", [snapshot_id])
    if not found:
        budget.spend(d1.execute(f"insert into loads (snapshot_id) values ({literal(snapshot_id)})"))
        found = d1.query("select load from loads where snapshot_id = ?", [snapshot_id])
    return int(found[0]["load"])


def snapshot_of(d1: D1, load: int) -> str:
    [row] = d1.query("select snapshot_id from loads where load = ?", [load])
    return str(row["snapshot_id"])


def prepare(d1: D1, tables: dict[str, D1Table]) -> None:
    """Apply the schema. A table whose columns changed is dropped and loaded again from the archive.

    A table no longer published loses its view and its pointer, so it can't hold the shown load back.
    """
    d1.execute(BOOKKEEPING)
    for row in d1.query("select table_name, schema_hash from loaded"):
        name = row["table_name"]
        if name not in tables:
            logging.info(f"{name}: no longer published, so the ask box stops showing it")
            d1.execute(f"drop view if exists ask_{name}; delete from loaded where table_name = {literal(name)};")
        elif row["schema_hash"] != schema_hash(name, tables[name]):
            logging.info(f"{name}: its columns changed, so it is dropped and loaded again")
            d1.execute(
                f"drop view if exists ask_{name}; drop table if exists {name};"
                f" delete from loaded where table_name = {literal(name)};"
            )
    d1.execute(schema_sql(tables))


def hashes_valid_at(d1: D1, name: str, load: int) -> set[str]:
    found: set[str] = set()
    after = 0
    while True:
        page = d1.query(
            f"select rowid, row_hash from {name} where rowid > ? and valid_from <= ?"
            " and (valid_to is null or valid_to > ?) order by rowid limit ?",
            [after, load, load, HASH_PAGE],
        )
        found.update(row["row_hash"] for row in page)
        if len(page) < HASH_PAGE:
            return found
        after = page[-1]["rowid"]


def unquoted(text_literal: str) -> str:
    return text_literal[1:-1].replace("''", "'")


def bound(head: str, row: list[str]) -> Statement:
    """One row whose literals are too long for a statement, its text sent as bound values instead.

    A bound value doesn't count toward the statement's length, and it is stored exactly as its literal is.
    """
    texts = tuple(unquoted(value) for value in row if value.startswith("'"))
    placeholders = ", ".join("?" if value.startswith("'") else value for value in row)
    return f"{head}({placeholders});", texts, 1


def insert_statements(name: str, table: D1Table, load: int, rows: dict[str, Row]) -> Iterable[Statement]:
    """Multi-row inserts kept under D1's statement length in bytes, each with its row count.

    A row too long to fit a statement by itself, like a long CRS bill summary, goes alone with bound values.
    """
    names = ", ".join([c.name for c in columns(table.row)] + ["row_hash", "valid_from"])
    head = f"insert into {name} ({names}) values "
    values: list[str] = []
    size = len(head.encode())
    for row_hash, row in rows.items():
        literals = [*row, literal(row_hash), str(load)]
        value = "(" + ", ".join(literals) + ")"
        value_size = len(value.encode()) + 2
        if len(head.encode()) + value_size > STATEMENT_BYTES:
            logging.info(f"{name}: a row of {value_size:,} bytes goes alone, its text as bound values")
            yield bound(head, literals)
            continue
        if values and size + value_size > STATEMENT_BYTES:
            yield head + ", ".join(values) + ";", (), len(values)
            values, size = [], len(head.encode())
        values.append(value)
        size += value_size
    if values:
        yield head + ", ".join(values) + ";", (), len(values)


def close_statements(name: str, load: int, row_hashes: list[str]) -> Iterable[Statement]:
    for start in range(0, len(row_hashes), HASHES_PER_UPDATE):
        chunk = row_hashes[start : start + HASHES_PER_UPDATE]
        listed = ", ".join(literal(row_hash) for row_hash in chunk)
        yield (
            f"update {name} set valid_to = {load} where valid_to is null and row_hash in ({listed});",
            (),
            len(chunk),
        )


def run_within(d1: D1, budget: Budget, statements: Iterable[Statement]) -> None:
    for sql, params, rows in statements:
        if not budget.allows(rows):
            raise OutOfBudget
        budget.spend(d1.execute(sql, params))


RowsFor = Callable[[str, D1Table, str], list[Row]]


def load_table(
    d1: D1, name: str, table: D1Table, load: int, rows_for: RowsFor, budget: Budget
) -> bool:
    """Bring one table to the given load. True when its pointer moved; False when the budget ran out first."""
    snapshot_id = snapshot_of(d1, load)
    target = hashed(rows_for(name, table, snapshot_id))
    have = hashes_valid_at(d1, name, load)
    added = {row_hash: row for row_hash, row in target.items() if row_hash not in have}
    gone = sorted(have - target.keys())
    if not budget.allows(1):
        return False
    budget.spend(d1.execute(
        f"insert into loaded (table_name, schema_hash, pending_load) values"
        f" ({literal(name)}, {literal(schema_hash(name, table))}, {load})"
        f" on conflict (table_name) do update set pending_load = {load};"
    ))
    try:
        run_within(d1, budget, close_statements(name, load, gone))
        run_within(d1, budget, insert_statements(name, table, load, added))
        run_within(
            d1,
            budget,
            [(f"update loaded set current_load = {load}, pending_load = null where table_name = {literal(name)};", (), 1)],
        )
    except OutOfBudget:
        logging.info(f"{name}: stopped at the day's write allowance; snapshot {snapshot_id} resumes next run")
        return False
    logging.info(f"{name}: at snapshot {snapshot_id}, {len(added):,} rows added and {len(gone):,} closed")
    return True


def prune(d1: D1, tables: dict[str, D1Table], today: date, budget: Budget) -> None:
    """Delete rows closed before the oldest load still within KEPT_DAYS, if the budget holds them all."""
    cutoff = (today - timedelta(days=KEPT_DAYS)).isoformat()
    kept = [
        row["load"] for row in d1.query("select load, snapshot_id from loads") if row["snapshot_id"][:10] >= cutoff
    ]
    if not kept:
        return
    oldest_kept = min(kept)
    for name in tables:
        [row] = d1.query(f"select count(*) as n from {name} where valid_to is not null and valid_to <= ?", [oldest_kept])
        if row["n"] and budget.allows(row["n"]):
            budget.spend(d1.execute(f"delete from {name} where valid_to is not null and valid_to <= {oldest_kept};"))


def load_snapshot(
    d1: D1,
    snapshot_id: str,
    rows_for: RowsFor,
    sizes: dict[str, int],
    budget: Budget,
    today: date,
    tables: dict[str, D1Table] = D1_TABLES,
) -> bool:
    """Bring every table to snapshot_id, smallest first, resuming a part-done load of it where one is pending.

    True when every table reached it. Stops quietly at the write budget; the next run carries on.
    """
    prepare(d1, tables)
    load = load_number(d1, snapshot_id, budget)
    state = {row["table_name"]: row for row in d1.query("select * from loaded")}
    for name in sorted(tables, key=lambda table_name: sizes.get(table_name, 0)):
        pending = state.get(name, {}).get("pending_load")
        if pending is not None and int(pending) < load:
            logging.info(f"{name}: load {pending} is unfinished and {snapshot_id} supersedes it; abandoning it")
            pending = None
        if pending not in (None, load) and not load_table(d1, name, tables[name], int(pending), rows_for, budget):
            return False
        behind = state.get(name, {}).get("current_load") != load
        if behind and not load_table(d1, name, tables[name], load, rows_for, budget):
            return False
    prune(d1, tables, today, budget)
    return True


def parquet_rows(store: "ObjectStore", work_dir: Path) -> RowsFor:
    """Read a table's rows from a snapshot's archive, as SQL literals."""
    import duckdb

    def rows_for(name: str, table: D1Table, snapshot_id: str) -> list[Row]:
        path = work_dir / snapshot_id / f"{name}.parquet"
        if not path.exists() and not store.get_file(f"archive/{snapshot_id}/{name}.parquet", path):
            raise SystemExit(f"archive/{snapshot_id}/{name}.parquet is not in the bucket")
        names = ", ".join(c.name for c in columns(table.row))
        where = f" where {table.where}" if table.where else ""
        with duckdb.connect() as connection:
            found = connection.execute(f"select {names} from read_parquet(?){where}", [str(path)]).fetchall()
        return [tuple(literal(value) for value in row) for row in found]

    return rows_for


def parquet_sizes(store: "ObjectStore", work_dir: Path, snapshot_id: str, tables: Iterable[str]) -> dict[str, int]:
    import duckdb

    sizes = {}
    for name in tables:
        path = work_dir / snapshot_id / f"{name}.parquet"
        if not path.exists() and not store.get_file(f"archive/{snapshot_id}/{name}.parquet", path):
            raise SystemExit(f"archive/{snapshot_id}/{name}.parquet is not in the bucket")
        with duckdb.connect() as connection:
            [(count,)] = connection.execute("select count(*) from read_parquet(?)", [str(path)]).fetchall()
        sizes[name] = count
    return sizes


def load_from_store(store: "ObjectStore", d1: D1, snapshot_id: str, budget: int, today: date) -> bool:
    spent = day_budget(d1, budget, today)
    if spent.left <= 0:
        logging.info(f"D1: the day's write allowance is already spent; {snapshot_id} loads on a later run")
        return False
    with tempfile.TemporaryDirectory() as work:
        work_dir = Path(work)
        sizes = parquet_sizes(store, work_dir, snapshot_id, D1_TABLES)
        logging.info("rows per table: " + ", ".join(f"{n} {c:,}" for n, c in sorted(sizes.items())))
        start = spent.left
        finished = load_snapshot(d1, snapshot_id, parquet_rows(store, work_dir), sizes, spent, today)
        logging.info(f"D1: {start - spent.left:,} rows written; {'all tables at' if finished else 'still loading'} {snapshot_id}")
        return finished
