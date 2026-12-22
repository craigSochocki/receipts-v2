"""Loading parsed vote rows into a DuckDB table.

Ten years of roll calls are millions of member positions; inserting them a row at a time takes minutes,
so the rows go through a CSV file DuckDB copies in at once. A blank field reads back as null.
The CSV's dialect is spelled out rather than sniffed: a position as filed can hold a comma ("Present,
Giving Live Pair", a name in a Speaker election), and a sniffer reading a sample with none of them
guesses that nothing is quoted. The line size is spelled out too: the reader's default cap is 2 MB,
and one field can run longer — a bill's whole text is one field, and the defense authorization's
runs 3.3 MB (the real-data build, Dec 21, 2026).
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
            writer = csv.writer(file, lineterminator="\n")
            written = 0
            for row in rows:
                writer.writerow(row)
                written += 1
        if written:
            session.execute(
                f"copy {table} from '{path}' (format csv, header false, auto_detect false,"
                " delim ',', quote '\"', escape '\"', max_line_size 67108864)"
            )
