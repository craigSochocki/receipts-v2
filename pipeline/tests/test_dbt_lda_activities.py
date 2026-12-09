"""Votes plan Task 5, PR 1: stg_lda__activities from the fixture world's four placeholder filings."""

import json

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_a_registration_is_left_out_and_an_amendment_replaces_the_report_it_amends(built):
    rows = query(built, "select filing_uuid, filing_type, general_issue_code from stg_lda__activities order by 1, 3")
    assert rows == [
        ("00000000-0000-0000-0000-000000000003", "1A", "TAX"),
        ("00000000-0000-0000-0000-000000000004", "Q1", "DEF"),
    ]


def test_income_and_expenses_are_whole_cents_and_a_filing_prints_one_or_neither(built):
    rows = query(built, "select client_name, income_cents, expenses_cents from stg_lda__activities order by 1")
    assert rows == [("PLACEHOLDER CORP", 4_500_050, None), ("PLACEHOLDER IN-HOUSE INC", None, 12_000_000)]


def test_retrieved_on_is_null_without_a_manifest_and_the_fetch_day_with_one(built, tmp_path):
    assert query(built, "select distinct retrieved_on from stg_lda__activities") == [(None,)]
    raw = copy_fixtures(tmp_path)
    (raw / "manifest.json").write_text(json.dumps({"fetched_at": "2026-12-08T07:00:00+00:00", "files": []}))
    work = tmp_path / "work"
    assert build(raw, work).returncode == 0
    assert query(work, "select distinct retrieved_on::varchar from stg_lda__activities") == [("2026-12-08",)]
