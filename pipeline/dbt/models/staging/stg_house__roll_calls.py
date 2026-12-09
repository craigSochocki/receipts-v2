"""The House Clerk's roll calls saved, one row per roll call, totals as filed.

Parsing lives in votes.house, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from votes.house import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, session integer, chamber varchar, roll_number integer, vote_date date,
    question varchar, vote_type varchar, result varchar, legis_num varchar, description varchar,
    amendment_number varchar, amendment_author varchar,
    yea_total integer, nay_total integer, present_total integer, not_voting_total integer, source_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    roll_calls = read_saved(Path(dbt.config.get("raw_dir")))
    rows = (
        (
            roll_call.congress, roll_call.session, "H", roll_call.roll_number, roll_call.vote_date,
            roll_call.question, roll_call.vote_type, roll_call.result, roll_call.legis_num, roll_call.description,
            roll_call.amendment_number, roll_call.amendment_author,
            roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total, url,
        )
        for roll_call, url in roll_calls
    )
    load_rows(session, "house_roll_calls", COLUMNS, rows)
    return session.table("house_roll_calls")
