"""One row per lobbying activity in the LD-2 filings saved from lda.gov (lobbying.lda).

A filing's registration (RR, RA) is left out: it says what a registrant expects to lobby on, not what it
did. A quarter's report and an amendment to it are the same registrant and client for the same quarter, so
the newest one posted stands alone and the older ones are dropped (my reading of how amendments work; the
API names no filing an amendment replaces). Income and expenses are the filing's, repeated on each of its
activities; a filing prints one or the other, or neither. retrieved_on is the day the files were fetched,
from the raw manifest, so a screen can cite it as the LDA terms ask; null where there is no manifest.
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from lobbying.lda import read_saved
from votes.table import load_rows

COLUMNS = """
    filing_uuid varchar, filing_type varchar, filing_year integer, filing_period varchar,
    posted_at varchar, registrant_id bigint, registrant_name varchar, client_id bigint, client_name varchar,
    general_issue_code varchar, description varchar, income_cents bigint, expenses_cents bigint,
    filing_document_url varchar, retrieved_on date
"""
REGISTRATIONS = ("RR", "RA")


def cents(amount: str | None) -> int | None:
    return None if amount is None else int(Decimal(amount) * 100)


def retrieved_on(raw_dir: Path) -> date | None:
    manifest = raw_dir / "manifest.json"
    if not manifest.exists():
        return None
    return date.fromisoformat(json.loads(manifest.read_text())["fetched_at"][:10])


def standing(filings: list[dict]) -> list[dict]:
    """Registrations out; of the reports for one registrant, client and quarter, the newest posted."""
    newest: dict[tuple, dict] = {}
    for filing in filings:
        if filing["filing_type"] in REGISTRATIONS:
            continue
        key = (filing["registrant"]["id"], filing["client"]["id"], filing["filing_year"], filing["filing_period"])
        if key not in newest or filing["dt_posted"] > newest[key]["dt_posted"]:
            newest[key] = filing
    return list(newest.values())


def model(dbt, session):
    dbt.config(materialized="table")
    raw_dir = Path(dbt.config.get("raw_dir"))
    fetched = retrieved_on(raw_dir)
    rows = (
        (
            filing["filing_uuid"], filing["filing_type"], filing["filing_year"], filing["filing_period"],
            filing["dt_posted"], filing["registrant"]["id"], filing["registrant"]["name"],
            filing["client"]["id"], filing["client"]["name"], activity["general_issue_code"],
            activity["description"], cents(filing["income"]), cents(filing["expenses"]),
            filing["filing_document_url"], fetched,
        )
        for filing in standing(read_saved(raw_dir))
        for activity in filing["lobbying_activities"]
    )
    load_rows(session, "lda_activities", COLUMNS, rows)
    return session.table("lda_activities")
