"""A preview of every published table, for the run page: row count, columns and types, and a few rows.

Run after the build: python3 -m publish.preview pipeline/.build/receipts.duckdb. It prints Markdown and, in GitHub
Actions, adds it to the run's summary so it can be read without opening the log.
"""

import os
import sys
from pathlib import Path

from model.published import PUBLISHED

SAMPLE_ROWS = 3
LONGEST_VALUE = 60


def shown(value: object) -> str:
    text = "" if value is None else str(value).replace("|", "/").replace("\n", " ")
    return text if len(text) <= LONGEST_VALUE else text[: LONGEST_VALUE - 1] + "…"


def table_markdown(name: str, rows: int, columns: list[tuple[str, str]], sample: list[tuple]) -> str:
    header = "| " + " | ".join(column for column, _ in columns) + " |"
    rule = "|" + " --- |" * len(columns)
    body = ["| " + " | ".join(shown(value) for value in row) + " |" for row in sample]
    types = ", ".join(f"{column} {kind}" for column, kind in columns)
    return "\n".join([f"### {name}", f"{rows:,} rows. Columns: {types}", "", header, rule, *body, ""])


def preview(connection) -> str:
    parts = ["## Published tables, a preview", ""]
    for name in PUBLISHED:
        rows = connection.sql(f'select count(*) from "{name}"').fetchall()[0][0]
        columns = [(row[0], row[1]) for row in connection.sql(f'describe "{name}"').fetchall()]
        sample = connection.sql(f'select * from "{name}" limit {SAMPLE_ROWS}').fetchall()
        parts.append(table_markdown(name, rows, columns, sample))
    return "\n".join(parts)


def main(argv: list[str] | None = None) -> None:
    import duckdb

    arguments = sys.argv[1:] if argv is None else argv
    text = preview(duckdb.connect(arguments[0], read_only=True))
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with Path(summary).open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")


if __name__ == "__main__":
    main()
