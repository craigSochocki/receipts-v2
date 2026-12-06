import csv
from pathlib import Path

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_refunds_and_memos_stay_out_of_the_itemized_total(built):
    [(cents,)] = query(
        built, "select individual_itemized_cents from house_candidate_totals where candidate_id = 'H6XX01001'"
    )
    assert cents == 250050 + 30000


def test_candidate_money_stays_out_of_the_itemized_total(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_individual_row(raw, transaction_type="15C", amount="5000", source_id="4000000000000000099")
    result = build(raw, tmp_path)
    assert result.returncode == 0, result.stdout
    [(cents,)] = query(
        tmp_path, "select individual_itemized_cents from house_candidate_totals where candidate_id = 'H6XX01001'"
    )
    assert cents == 250050 + 30000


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


def test_clean_filings_are_not_behind(built):
    assert query(built, "select count(*) from house_candidate_totals where rows_behind_summary") == [(0,)]


def test_rows_above_the_summary_block_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "1000.00")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "FAIL 1 assert_member_rows_never_exceed_fec" in result.stdout


def test_rows_below_the_summary_pass_and_are_marked_behind(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "9999.00")
    result = build(raw, tmp_path)
    assert result.returncode == 0, result.stdout
    rows = set(query(tmp_path, "select candidate_id, rows_behind_summary from house_candidate_totals"))
    assert ("H6XX01001", True) in rows
    assert ("H6XX03003", False) in rows


def test_rows_without_a_summary_block_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    drop_summary_row(raw, "C90000002")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "FAIL 1 assert_member_rows_never_exceed_fec" in result.stdout


def append_individual_row(raw: Path, transaction_type: str, amount: str, source_id: str) -> None:
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    fields = indiv.read_text().splitlines()[0].split("|")
    fields[5], fields[14], fields[20] = transaction_type, amount, source_id
    with indiv.open("a") as file:
        file.write("|".join(fields) + "\n")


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
