"""Every senator's position on each Senate roll call saved, as filed."""

from dataclasses import astuple
from pathlib import Path

from votes.senate import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, session integer, chamber varchar, roll_number integer,
    member_id varchar, party varchar, state varchar, position varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    roll_calls = read_saved(Path(dbt.config.get("raw_dir")))
    rows = (
        (roll_call.congress, roll_call.session, "S", roll_call.roll_number, *astuple(position))
        for roll_call, _ in roll_calls
        for position in roll_call.positions
    )
    load_rows(session, "senate_positions", COLUMNS, rows)
    return session.table("senate_positions")
