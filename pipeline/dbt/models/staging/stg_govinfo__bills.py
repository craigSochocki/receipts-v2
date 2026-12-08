"""GovInfo's Bill Status record of each bill of the Congresses fetched, one row per bill, as saved.

Reading lives in bills.billstatus, so the tests and this model read a record the same way.
"""

from pathlib import Path

from bills.billstatus import read_billstatus
from bills.govinfo import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, bill_type varchar, bill_number integer, title varchar, short_title varchar,
    summary_text varchar, summary_first_sentence varchar, summary_as_of date, summary_version varchar,
    policy_area varchar, sponsor_bioguide_id varchar, cosponsor_count integer, introduced_on date,
    latest_action_on date, latest_action varchar, update_date varchar, congressgov_url varchar,
    source_url varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    saved = read_saved(Path(dbt.config.get("raw_dir")))
    rows = (
        (
            bill.key.congress, bill.key.bill_type, bill.key.number, bill.title, bill.short_title,
            bill.summary_text, bill.summary_first_sentence, bill.summary_as_of, bill.summary_version,
            bill.policy_area, bill.sponsor_bioguide_id, bill.cosponsor_count, bill.introduced_on,
            bill.latest_action_on, bill.latest_action, bill.update_date, bill.congressgov_url,
            source_url,
        )
        for bill, source_url in ((read_billstatus(xml), url) for xml, url in saved)
    )
    load_rows(session, "govinfo_bills", COLUMNS, rows)
    return session.table("govinfo_bills")
