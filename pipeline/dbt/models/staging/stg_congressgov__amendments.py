"""Congress.gov's record of each amendment a roll call was on, one row per amendment vote, as saved.

A row whose amendment Congress.gov's records didn't name has blank amendment fields; a warning check lists
it. Reading lives in bills.read, so the tests and this model read a record the same way.
"""

from pathlib import Path

from bills.congressgov import read_saved
from bills.read import read_amendments
from votes.table import load_rows

COLUMNS = """
    congress integer, bill_type varchar, bill_number integer, vote_chamber varchar, vote_amendment integer,
    amendment_type varchar, amendment_number integer, description varchar, purpose varchar,
    sponsor_bioguide_id varchar, sponsor_name varchar, latest_action_on date, latest_action varchar,
    congressgov_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    saved = read_saved(Path(dbt.config.get("raw_dir")))
    amendments = (
        amendment for key, response in saved for amendment in read_amendments(key, response)
    )
    rows = (
        (
            a.bill.congress,
            a.bill.bill_type,
            a.bill.number,
            a.vote.chamber,
            a.vote.number,
            a.amendment_type,
            a.amendment_number,
            a.description,
            a.purpose,
            a.sponsor_bioguide_id,
            a.sponsor_name,
            a.latest_action_on,
            a.latest_action,
            a.congressgov_url,
        )
        for a in amendments
    )
    load_rows(session, "congressgov_amendments", COLUMNS, rows)
    return session.table("congressgov_amendments")
