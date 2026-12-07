"""The money tables lost their house_ prefix and gained an office column, with no House figure changed."""

import json
from pathlib import Path

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt

BEFORE = json.loads((Path(__file__).parent / "fixtures" / "house_tables_before_office.json").read_text())


@pytest.mark.parametrize("table", sorted(BEFORE))
def test_house_rows_are_unchanged_by_the_rename(built, table):
    columns = ", ".join(BEFORE[table]["columns"])
    rows = query(built, f"select {columns} from {table} where office = 'H' order by all")
    as_text = [[str(value) if value is not None else None for value in row] for row in rows]
    assert as_text == BEFORE[table]["rows"]
