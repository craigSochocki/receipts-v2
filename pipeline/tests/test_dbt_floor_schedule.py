"""The House floor schedule staged from its weekly files. Fixture data is placeholder."""

from dbt_runner import query


def test_each_scheduled_item_is_a_row_with_its_week_and_category(built):
    rows = query(
        built,
        "select week_date::varchar, category, bill_key, removed_at is not null, source_url "
        "from stg_house__floor_schedule order by item_id",
    )
    url = "https://docs.house.gov/billsthisweek/20260831/20260831.xml"
    assert rows == [
        ("2026-08-31", "suspension", "119-hr-9991", False, url),
        ("2026-08-31", "suspension", "119-s-442", True, url),
        ("2026-08-31", "rule", "119-hres-1500", False, url),
        ("2026-08-31", "rule", "119-hjres-12", False, url),
        ("2026-08-31", "may_be_considered", None, False, url),
    ]
