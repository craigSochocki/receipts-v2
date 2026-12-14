"""Our own saved copy of each campaign home or issues page, one row per page.

Parsing lives in statements.live_pages, so the fetch, the tests and this model read a file the same way.
"""

from datetime import datetime
from pathlib import Path

from statements.live_pages import read_saved
from votes.table import load_rows

COLUMNS = """
    candidate_id varchar, site varchar, asked_url varchar, served_url varchar,
    file varchar, sha256 varchar, saved_at timestamptz
"""


def model(dbt, session):
    dbt.config(materialized="table")
    rows = (
        (
            candidate_id, site, page.asked_url, page.served_url,
            page.file, page.sha256, datetime.fromisoformat(page.saved_at),
        )
        for candidate_id, site, page in read_saved(Path(dbt.config.get("raw_dir")))
    )
    load_rows(session, "campaign_pages", COLUMNS, rows)
    return session.table("campaign_pages")
