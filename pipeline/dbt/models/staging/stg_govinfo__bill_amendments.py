"""The amendment items in GovInfo's Bill Status files, one row per item per recorded vote it claims.

An item with no recorded vote gets one row with the vote fields null. Reading lives in
bills.billstatus, so the tests and this model read a record the same way. The recorded
votes are the bridge to the amendments table: the House Clerk's amendment number is a
different numbering from the H.Amdt. number GovInfo carries, so items join to roll
calls, never to amendment numbers.
"""

from pathlib import Path

from bills.billstatus import read_billstatus_amendments
from bills.govinfo import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, bill_type varchar, bill_number integer, amendment_number varchar,
    amendment_type varchar, description varchar, purpose varchar,
    vote_chamber varchar, vote_session integer, vote_roll_number integer
"""


def model(dbt, session):
    dbt.config(materialized="table")
    saved = read_saved(Path(dbt.config.get("raw_dir")))
    rows = (
        (
            key.congress, key.bill_type, key.number, item["number"], item["type"],
            item["description"], item["purpose"],
            vote["chamber"], vote["session"], vote["roll_number"],
        )
        for xml, _url in saved
        for key, items in (read_billstatus_amendments(xml),)
        for item in items
        for vote in item["votes"] or [{"chamber": None, "session": None, "roll_number": None}]
    )
    load_rows(session, "govinfo_bill_amendments", COLUMNS, rows)
    return session.table("govinfo_bill_amendments")
