"""The Senate's roll calls fetched for this cycle, one row per roll call, totals as the file prints them.

Parsing lives in votes.senate, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from votes.senate import read_cycle

COLUMNS = """
    congress integer, session integer, chamber varchar, roll_number integer, vote_date date,
    modified_at timestamp, question varchar, title varchar, result varchar, majority_requirement varchar,
    document_type varchar, document_number varchar, document_name varchar,
    amendment_number varchar, amendment_purpose varchar,
    yea_total integer, nay_total integer, present_total integer, not_voting_total integer,
    tie_breaker_by varchar, tie_breaker_vote varchar, source_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    roll_calls = read_cycle(Path(dbt.config.get("raw_dir")), int(dbt.config.get("cycle")))
    rows = [
        (
            roll_call.congress, roll_call.session, "S", roll_call.roll_number, roll_call.vote_date,
            roll_call.modified_at, roll_call.question, roll_call.title, roll_call.result,
            roll_call.majority_requirement, roll_call.document_type, roll_call.document_number,
            roll_call.document_name, roll_call.amendment_number, roll_call.amendment_purpose,
            roll_call.yea_total, roll_call.nay_total, roll_call.present_total, roll_call.not_voting_total,
            roll_call.tie_breaker_by, roll_call.tie_breaker_vote, url,
        )
        for roll_call, url in roll_calls
    ]
    session.execute(f"create or replace temp table senate_roll_calls ({COLUMNS})")
    if rows:
        session.executemany(f"insert into senate_roll_calls values ({', '.join('?' * len(rows[0]))})", rows)
    return session.table("senate_roll_calls")
