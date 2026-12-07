"""Senate money joins the House's in the same tables (placeholder candidates)."""

import pytest
from dbt_runner import FIXTURES, build, copy_project, query

pytestmark = pytest.mark.dbt


def test_a_senator_not_up_until_2030_keeps_this_cycles_money(built):
    assert query(built, "select office from candidates where candidate_id = 'S4MI00002'") == [("S",)]
    rows = query(
        built,
        "select office, committee_id, amount_cents from contributions where candidate_id = 'S4MI00002'",
    )
    assert rows == [("S", "C90000007", 80000)]


def test_a_senator_up_in_2026_is_in_with_their_committee(built):
    rows = query(built, "select candidate_id, office from committees where committee_id = 'C90000005'")
    assert rows == [("S6XX00001", "S")]


def test_senate_totals_are_checked_against_fecs_summary(built):
    rows = query(
        built,
        "select individual_itemized_cents, fec_summary_status from candidate_totals"
        " where candidate_id = 'S4MI00002'",
    )
    assert rows == [(80000, "matches")]


def test_a_senate_member_file_is_published(built):
    paths = {row[0] for row in query(built, "select path from member_screens")}
    assert {"members/S4MI00002.json", "members/S6XX00001.json"} <= paths


def test_the_blocking_check_catches_a_dropped_senate_row(tmp_path):
    project = copy_project(tmp_path)
    model = project / "models" / "published" / "contributions.sql"
    model.write_text(model.read_text().replace(
        "from individual_rows", "from individual_rows where source_id != '4000000000000000008'"
    ))
    result = build(FIXTURES, tmp_path, project=project)
    assert result.returncode != 0
    assert "assert_published_gifts_match_raw_file" in result.stdout
