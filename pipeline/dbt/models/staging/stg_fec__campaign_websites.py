"""The web address each serving member's campaign committee gave the FEC, one row per committee.

Parsing lives in statements.fec_websites, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from statements.fec_websites import read_saved
from votes.table import load_rows

COLUMNS = "candidate_id varchar, committee_id varchar, committee_name varchar, website varchar"


def model(dbt, session):
    dbt.config(materialized="table")
    rows = (
        (site.candidate_id, site.committee_id, site.committee_name, site.website)
        for site in read_saved(Path(dbt.config.get("raw_dir")))
    )
    load_rows(session, "campaign_websites", COLUMNS, rows)
    return session.table("campaign_websites")
