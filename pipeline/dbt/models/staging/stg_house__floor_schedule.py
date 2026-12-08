"""Each item on the House's weekly floor schedule, one row per item per week, as posted.

Parsing lives in schedule.house, so the fetch, the tests and this model read a file the same way.
"""

from pathlib import Path

from schedule.house import read_saved
from votes.table import load_rows

COLUMNS = """
    congress integer, week_date date, item_id varchar, category varchar, legis_num varchar,
    bill_key varchar, floor_text varchar, added_at timestamp, removed_at timestamp, source_url varchar,
    saved_sha256 varchar
"""


def model(dbt, session):
    dbt.config(materialized="table")
    weeks = read_saved(Path(dbt.config.get("raw_dir")))
    rows = (
        (
            week.congress, week.week_date, item.item_id, item.category, item.legis_num,
            item.bill_key, item.floor_text, item.added_at, item.removed_at, url, sha256,
        )
        for week, url, sha256 in weeks
        for item in week.items
    )
    load_rows(session, "house_floor_schedule", COLUMNS, rows)
    return session.table("house_floor_schedule")
