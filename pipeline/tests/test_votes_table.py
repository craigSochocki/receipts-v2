"""Loading parsed vote rows through a CSV file."""

import duckdb

from votes.table import load_rows


def test_a_position_holding_a_comma_loads_whole_among_many_without_one():
    session = duckdb.connect()
    rows = [(115, "S288", "Yea")] * 30_000 + [(115, "S288", "Present, Giving Live Pair"), (118, "E000071", None)]
    load_rows(session, "positions", "congress integer, member_id varchar, position varchar", rows)
    assert session.execute("select count(*) from positions").fetchone() == (30_002,)
    assert session.execute("select position from positions where position like 'Present%'").fetchall() == [
        ("Present, Giving Live Pair",)
    ]
    assert session.execute("select position from positions where member_id = 'E000071'").fetchone() == (None,)


def test_a_field_longer_than_the_readers_default_line_loads_whole():
    session = duckdb.connect()
    text = "Section 1. " + "A long bill. " * 300_000
    load_rows(session, "texts", "congress integer, body varchar", [(119, text)])
    assert session.execute("select length(body) from texts").fetchone() == (len(text),)
