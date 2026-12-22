"""upcoming.json: the House's posted schedule for this week and later, with each bill's details. Fixture data is
placeholder: the week of Aug 31, 2026 from the shared world, and a week of Jan 5 written here for the bills the
fixture votes and Bill Status record cover."""

import json
import re

import pytest
from dbt_runner import build, copy_fixtures, query

from model.screens import UpcomingScreen
from publish.check import check_screen

pytestmark = pytest.mark.dbt

JANUARY = """<?xml version="1.0" encoding="utf-8"?>
<floorschedule congress-num="119" week-date="2026-01-05">
  <category type="Items that may be considered under suspension of the rules" sort-order="1">
    <floor-items>
      <floor-item id="800001" add-date="2026-01-02T09:00:00.000" remove-date="" sort-order="1">
        <legis-num>S. 9999</legis-num><floor-text>Placeholder Act of 2026</floor-text>
      </floor-item>
      <floor-item id="800002" add-date="2026-01-02T09:00:00.000" remove-date="" sort-order="2">
        <legis-num>H.R. 9999</legis-num><floor-text>Placeholder the House votes on that week</floor-text>
      </floor-item>
    </floor-items>
  </category>
</floorschedule>
"""


def upcoming(tmp_path, as_of: str, latest_action: str | None = None) -> dict:
    raw = copy_fixtures(tmp_path)
    if latest_action is not None:
        record = raw / "2026" / "govinfo_bills" / "119" / "s" / "BILLSTATUS-119s9999.xml"
        action = f"<latestAction><actionDate>2026-01-06</actionDate><text>{latest_action}</text></latestAction>"
        record.write_text(re.sub(r"<latestAction>.*?</latestAction>", action, record.read_text(), flags=re.DOTALL))
    (raw / "2026" / "house_schedule" / "119" / "20260105.xml").write_text(JANUARY)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", as_of)
        result = build(raw, tmp_path, select=("+upcoming_screen",))
    assert result.returncode == 0, result.stdout[-3000:]
    [(path, body)] = query(tmp_path, "select path, body from upcoming_screen")
    check_screen(UpcomingScreen, path, body)
    return json.loads(body)


def test_a_week_still_running_lists_its_items_without_the_pulled_one(tmp_path):
    screen = upcoming(tmp_path, "2026-09-02")
    assert [(item["legis_num"], item["category"]) for item in screen["items"]] == [
        ("H.Res. 1500", "rule"),
        ("H.J.Res. 12", "rule"),
        ("H.R. 9991", "suspension"),
        ("Senate Amendment to H.R. 9993", "may_be_considered"),
    ]
    assert {item["week_date"] for item in screen["items"]} == {"2026-08-31"}
    assert screen["items"][3]["bill_key"] is None and screen["items"][3]["title"] is None


def test_a_bill_carries_its_details_and_one_the_house_already_decided_is_left_out(tmp_path):
    [bill] = [item for item in upcoming(tmp_path, "2026-01-08")["items"] if item["week_date"] == "2026-01-05"]
    assert bill["bill_key"] == "119-s-9999"
    assert bill["short_title"] == "Placeholder Act of 2026"
    assert bill["summary_first_sentence"] == "This bill makes a placeholder change for tests."
    assert bill["cosponsor_count"] == 2
    assert bill["sponsor_name"] and bill["sponsor_party"] and bill["sponsor_state"]


def test_a_bill_passed_by_voice_that_week_is_left_out(tmp_path):
    closing = "Motion to reconsider laid on the table Agreed to without objection."
    items = upcoming(tmp_path, "2026-01-08", closing)["items"]
    assert "119-s-9999" not in {item["bill_key"] for item in items}


def test_with_nothing_ahead_the_list_is_empty_and_the_last_week_is_named(tmp_path):
    assert upcoming(tmp_path, "2026-09-07") == {
        "schema": "upcoming/1", "filed_thru": "2026-08-31", "items": [],
    }
