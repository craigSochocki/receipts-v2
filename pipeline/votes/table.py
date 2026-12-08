"""Loading parsed vote rows into a DuckDB table.

Ten years of roll calls are millions of member positions; inserting them a row at a time takes minutes,
so the rows go through a CSV file DuckDB copies in at once. A blank field reads back as null.
"""

import csv
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any


def load_rows(session: Any, table: str, columns: str, rows: Iterable[tuple]) -> None:
    session.execute(f"create or replace temp table {table} ({columns})")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"{table}.csv"
        with path.open("w", newline="") as file:
            writer = csv.writer(file)
            written = 0
            for row in rows:
                writer.writerow(row)
                written += 1
        if written:
            session.execute(f"copy {table} from '{path}' (format csv, header false)")
