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


def test_the_published_schedule_names_its_chamber_and_the_copy_it_came_from(built):
    rows = query(
        built,
        "select chamber, congress, item_id, bill_key, category, removed_at is not null, length(saved_sha256) "
        "from floor_schedule order by item_id",
    )
    assert rows == [
        ("H", 119, "900001", "119-hr-9991", "suspension", False, 64),
        ("H", 119, "900002", "119-s-442", "suspension", True, 64),
        ("H", 119, "900003", "119-hres-1500", "rule", False, 64),
        ("H", 119, "900004", "119-hjres-12", "rule", False, 64),
        ("H", 119, "900005", None, "may_be_considered", False, 64),
    ]
