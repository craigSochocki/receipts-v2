"""Each statement on a campaign page saved from the live site: a paragraph, list item or heading, word for word.

Parsing lives in statements.page_text, so the tests and this model read a page the same way.
"""

from datetime import datetime
from pathlib import Path

from statements.page_text import read_saved
from votes.table import load_rows

COLUMNS = """
    statement_id varchar, candidate_id varchar, site varchar, page_url varchar, block_number integer,
    exact_text varchar, page_sha256 varchar, saved_at timestamptz
"""


def model(dbt, session):
    dbt.config(materialized="table")
    rows = (
        (
            statement.statement_id, statement.candidate_id, statement.site, statement.page_url,
            statement.block_number, statement.exact_text, statement.page_sha256,
            datetime.fromisoformat(statement.saved_at),
        )
        for statement in read_saved(Path(dbt.config.get("raw_dir")))
    )
    load_rows(session, "campaign_statements", COLUMNS, rows)
    return session.table("campaign_statements")
