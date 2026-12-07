"""The House Clerk's roll calls fetched for this cycle, one row per roll call, totals as the file prints them.

Parsing lives in votes.house, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from votes.house import read_cycle

COLUMNS = """
    congress integer, session integer, chamber varchar, roll_number integer, vote_date date,
    question varchar, vote_type varchar, result varchar, legis_num varchar, description varchar,
    yea_total integer, nay_total integer, present_total integer, not_voting_total integer, source_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    roll_calls = read_cycle(Path(dbt.config.get("raw_dir")), int(dbt.config.get("cycle")))
    rows = [
        (
            roll_call.congress, roll_call.session, "H", roll_call.roll_number, roll_call.vote_date,
            roll_call.question, roll_call.vote_type, roll_call.result, roll_call.legis_num, roll_call.description,
            roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total, url,
        )
        for roll_call, url in roll_calls
    ]
    session.execute(f"create or replace temp table house_roll_calls ({COLUMNS})")
    if rows:
        session.executemany(f"insert into house_roll_calls values ({', '.join('?' * len(rows[0]))})", rows)
    return session.table("house_roll_calls")
