"""Every senator's position on each Senate roll call fetched for this cycle, as the Senate's file records it."""

from dataclasses import astuple
from pathlib import Path

from votes.senate import read_cycle

COLUMNS = """
    congress integer, session integer, chamber varchar, roll_number integer,
    member_id varchar, party varchar, state varchar, position varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    roll_calls = read_cycle(Path(dbt.config.get("raw_dir")), int(dbt.config.get("cycle")))
    rows = [
        (roll_call.congress, roll_call.session, "S", roll_call.roll_number, *astuple(position))
        for roll_call, _ in roll_calls
        for position in roll_call.positions
    ]
    session.execute(f"create or replace temp table senate_positions ({COLUMNS})")
    if rows:
        session.executemany("insert into senate_positions values (?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return session.table("senate_positions")
