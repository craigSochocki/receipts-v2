import csv
from pathlib import Path

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_refund_counts_and_memo_does_not(built):
    [(cents,)] = query(
        built, "select individual_itemized_cents from house_candidate_totals where candidate_id = 'H6XX01001'"
    )
    assert cents == 250050 - 10000 + 30000


def test_no_money_is_null_not_zero(built):
    [(individual, committee)] = query(
        built,
        "select individual_itemized_cents, committee_contributions_cents"
        " from house_candidate_totals where candidate_id = 'H6XX02002'",
    )
    assert individual is None and committee is None


def test_committee_money_per_candidate(built):
    rows = set(query(built, "select candidate_id, committee_contributions_cents from house_candidate_totals"))
    assert rows == {
        ("H6XX01001", 600000),
        ("H6XX02002", None),
        ("H6XX03003", 200000),
        ("H6XX04004", 150000),
    }


def test_the_gap_audit_is_zero_on_clean_filings(built):
    assert query(built, "select count(*) from member_total_gap where gap_cents != 0") == [(0,)]


def test_total_mismatch_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "9999.00")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "FAIL 1 assert_member_totals_match_fec" in result.stdout


def test_rows_without_a_summary_block_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    drop_summary_row(raw, "C90000002")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "FAIL 1 assert_member_totals_match_fec" in result.stdout


def summary_path(raw: Path) -> Path:
    return raw / "2026" / "committee_summary" / "committee_summary_2026.csv"


def rewrite_summary(raw: Path, change) -> None:
    with summary_path(raw).open(newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames
        rows = [row for row in map(change, reader) if row is not None]
    with summary_path(raw).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def set_summary_itemized(raw: Path, committee_id: str, amount: str) -> None:
    def change(row):
        return {**row, "INDV_ITEM_CONTB": amount} if row["CMTE_ID"] == committee_id else row

    rewrite_summary(raw, change)


def drop_summary_row(raw: Path, committee_id: str) -> None:
    rewrite_summary(raw, lambda row: None if row["CMTE_ID"] == committee_id else row)
