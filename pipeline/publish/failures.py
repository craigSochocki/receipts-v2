"""Print the rows each failed dbt check caught, so a red night says what FEC filed.

    python3 -m publish.failures pipeline/.build/receipts.duckdb pipeline/.raw/2026/cn/cn.txt

dbt build --store-failures keeps those rows in its audit schema. Where a row names a
candidate, the line FEC filed for that candidate follows it as written.
"""

import sys
from pathlib import Path

import duckdb

ROW_LIMIT = 20


def failed_checks(connection: duckdb.DuckDBPyConnection) -> dict[str, list[dict]]:
    tables = connection.execute(
        "select table_schema, table_name from information_schema.tables"
        " where table_schema like '%dbt_test__audit' order by table_name"
    ).fetchall()
    found = {}
    for schema, table in tables:
        result = connection.execute(f'select * from "{schema}"."{table}" limit {ROW_LIMIT}')
        columns = [column[0] for column in result.description]
        rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
        if rows:
            found[table] = rows
    return found


def filed_lines(candidate_file: Path, candidate_ids: set[str]) -> dict[str, str]:
    lines = {}
    with candidate_file.open(encoding="utf-8", errors="replace") as file:
        for line in file:
            candidate_id = line.split("|", 1)[0]
            if candidate_id in candidate_ids:
                lines[candidate_id] = line.rstrip("\n")
    return lines


def main(argv: list[str]) -> int:
    database, candidate_file = Path(argv[0]), Path(argv[1])
    with duckdb.connect(str(database), read_only=True) as connection:
        found = failed_checks(connection)
    ids = {row["candidate_id"] for rows in found.values() for row in rows if row.get("candidate_id")}
    lines = filed_lines(candidate_file, ids) if candidate_file.exists() else {}
    for check, rows in found.items():
        print(f"{check}: {len(rows)} row(s), at most {ROW_LIMIT} shown")
        for row in rows:
            print(f"  {row}")
            if row.get("candidate_id") in lines:
                print(f"    filed: {lines[row['candidate_id']]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
