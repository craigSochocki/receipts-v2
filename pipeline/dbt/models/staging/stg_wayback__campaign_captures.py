"""Each saved copy of a campaign site page on the Internet Archive, one row per page version.

Parsing lives in statements.wayback, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from statements.wayback import read_saved
from votes.table import load_rows

COLUMNS = """
    candidate_id varchar, campaign_year integer, site varchar, captured_at timestamp,
    page_url varchar, digest varchar, length bigint, archive_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    rows = (
        (
            site.candidate_id, site.campaign_year, site.site, capture.captured_at,
            capture.page_url, capture.digest, capture.length, capture.archive_url,
        )
        for site, capture in read_saved(Path(dbt.config.get("raw_dir")))
    )
    load_rows(session, "campaign_captures", COLUMNS, rows)
    return session.table("campaign_captures")
