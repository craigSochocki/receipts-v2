"""Each bill's own text from GovInfo's BILLS files, one row per bill: the newest stage's printing.

Reading and the newest-printing pick live in bills.billtext, so the tests and this model read a
file the same way. The texts stay a staging table, not a column of bill_details: bill_details is
published to D1 each night, and the sitting Congress's texts run to about 194 MB of plain text
(20,676 bills, Dec 21, 2026) — they ride the build's database, where the explainers' producer
joins them in, instead of the ask box's.
"""

from pathlib import Path

from bills.billtext import AmendmentPrinting, latest_per_bill, read_bill_text
from bills.govinfo_texts import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, bill_type varchar, bill_number integer, text_version varchar,
    text_stage varchar, bill_text varchar, source_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    saved = read_saved(Path(dbt.config.get("raw_dir")))
    parsed = []
    for session_, name, xml, url in saved:
        try:
            parsed.append((read_bill_text(name, xml, session_), url))
        except AmendmentPrinting:
            continue  # an amendment printing rides the zip; it is not one of the bill's texts
    latest = latest_per_bill([text for text, _ in parsed])
    urls = {text.key: url for text, url in parsed if latest[text.key] is text}
    rows = (
        (
            text.key.congress, text.key.bill_type, text.key.number, text.version,
            text.stage, text.text, urls[text.key],
        )
        for text in latest.values()
    )
    load_rows(session, "govinfo_bill_texts", COLUMNS, rows)
    return session.table("govinfo_bill_texts")
