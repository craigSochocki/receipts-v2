"""Step 5, Task 1: the forecast's starting point checked against House passage votes.

The fixture world's roll call 2 passes placeholder bill H.R. 9999 on Jan 7, 2026, Republican yea and Democrat
nay; roll call 3 is an amendment to it. Each test schedules H.R. 9999 the week of Jan 5 in one category.
"""

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt

WEEK = """<?xml version="1.0" encoding="utf-8"?>
<floorschedule congress-num="119" week-date="2026-01-05" create-date="2026-01-01T09:00:00.000"
    orig-publish-date="2026-01-01T09:00:00.000" update-date="2026-01-02T09:00:00.000">
  <category type="{category}" sort-order="1">
    <floor-items>
      <floor-item id="800001" add-date="2026-01-01T09:00:00.000" remove-date="{removed}" sort-order="1"
          publish-date="2026-01-01T09:00:00.000">
        <legis-num>H.R. 9999</legis-num>
        <floor-text>Placeholder Act of 2026</floor-text>
        <files />
      </floor-item>
    </floor-items>
  </category>
</floorschedule>
"""
SUSPENSION = "Items that may be considered under suspension of the rules"
RULE = "Items that may be considered pursuant to a rule"


# The tables these tests read; their builds make only these and what feeds them.
READS = ("+forecast_start_check",)


def check(tmp_path, category: str, removed: str = "") -> list[tuple]:
    raw = copy_fixtures(tmp_path)
    (raw / "2026" / "house_schedule" / "119" / "20260105.xml").write_text(
        WEEK.format(category=category, removed=removed)
    )
    result = build(raw, tmp_path / "work", select=READS)
    assert result.returncode == 0, result.stdout
    return query(
        tmp_path / "work",
        "select category, roll_calls, votes, start_share, majority_line_share, hindsight_line_share "
        "from forecast_start_check where congress = 119 and category is not null",
    )


def test_a_suspension_bill_starts_both_parties_at_yes_so_the_nay_is_a_miss(tmp_path):
    assert check(tmp_path, SUSPENSION) == [("suspension", 1, 2, 0.5, 1.0, 1.0)]


def test_a_bill_under_a_rule_starts_the_majority_yes_and_the_minority_no(tmp_path):
    assert check(tmp_path, RULE) == [("rule", 1, 2, 1.0, 1.0, 1.0)]


def test_a_bill_pulled_from_the_week_is_not_checked(tmp_path):
    assert check(tmp_path, RULE, removed="2026-01-02T09:00:00.000") == []
