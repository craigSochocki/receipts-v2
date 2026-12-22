import csv
import json
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from model.d1 import D1_TABLES
from model.published import PUBLISHED

pytestmark = pytest.mark.dbt

REPO = Path(__file__).parents[2]
SEED = REPO / "pipeline" / "dbt" / "seeds" / "ask_sample_questions.csv"
MODEL = REPO / "pipeline" / "dbt" / "models" / "screens" / "ask_samples.sql"


def samples_file(built: Path) -> dict:
    with duckdb.connect(str(built / "receipts.duckdb"), read_only=True) as connection:
        row = connection.execute("select body from ask_samples").fetchone()
    assert row is not None
    return json.loads(row[0])


def d1_holding(built: Path) -> sqlite3.Connection:
    """SQLite with D1's schema, loaded with the fixture world's published rows as D1 would hold them."""
    d1 = sqlite3.connect(":memory:")
    d1.executescript((REPO / "pipeline" / "d1" / "schema.sql").read_text())
    d1.execute("insert into loads values (1, 'fixture')")

    def as_d1(value: object) -> object:
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, Decimal):
            return float(value)
        return value

    with duckdb.connect(str(built / "receipts.duckdb"), read_only=True) as source:
        for name, table in D1_TABLES.items():
            where = f" where {table.where}" if table.where else ""
            rows = source.execute(f"select * from {name}{where}").fetchall()
            if not rows:  # the test world has no procedural vote, so that table stays empty
                continue
            marks = ", ".join("?" * (len(rows[0]) + 3))
            d1.executemany(
                f"insert into {name} values ({marks})",
                [(*map(as_d1, row), "hash", 1, None) for row in rows],
            )
            d1.execute("insert into loaded values (?, 'x', 1, null)", (name,))
    d1.execute("pragma query_only = on")
    return d1


def test_every_seed_question_is_answered_in_order(built):
    with SEED.open(newline="") as seed:
        questions = [(row["question"], row["query"]) for row in csv.DictReader(seed)]
    samples = samples_file(built)
    assert samples["schema"] == "ask-samples/1"
    assert [(sample["question"], sample["query"]) for sample in samples["samples"]] == questions


def test_each_answer_is_what_d1_gives_for_the_same_query(built):
    d1 = d1_holding(built)
    answered = 0
    for sample in samples_file(built)["samples"]:
        cursor = d1.execute(sample["query"])
        columns = [column[0] for column in cursor.description]
        rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
        assert sample["rows"] == rows, sample["question"]
        assert sample["columns"] == (columns if rows else []), sample["question"]
        answered += bool(rows)
    assert answered > 0


def test_the_model_reads_the_same_tables_as_d1_filtered_the_same_way():
    model = MODEL.read_text()
    assert set(D1_TABLES) <= set(PUBLISHED)
    for name, table in D1_TABLES.items():
        line = f"'{name}': " + (f'"{table.where}"' if table.where else "none")
        assert line in model, name
    assert model.count("': ") == len(D1_TABLES)
