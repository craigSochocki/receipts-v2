import csv
from datetime import date
from pathlib import Path

import pytest
from dbt_runner import FIXTURES, build, copy_fixtures, copy_project, query

pytestmark = pytest.mark.dbt


# The tables these tests read and the checks they expect to fail; their builds make only these and what feeds them.
READS = ("+candidate_totals", "+contributions", "+assert_published_gifts_match_raw_file")


def test_refunds_and_memos_stay_out_of_the_itemized_total(built):
    [(cents,)] = query(
        built, "select individual_itemized_cents from candidate_totals where candidate_id = 'H6XX01001'"
    )
    assert cents == 250050 + 30000


def test_candidate_money_stays_out_of_the_itemized_total(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_individual_row(raw, transaction_type="15C", amount="5000", source_id="4000000000000000099")
    result = build(raw, tmp_path, select=READS)
    assert result.returncode == 0, result.stdout
    [(cents,)] = query(
        tmp_path, "select individual_itemized_cents from candidate_totals where candidate_id = 'H6XX01001'"
    )
    assert cents == 250050 + 30000


def test_no_money_is_null_not_zero(built):
    [(individual, committee)] = query(
        built,
        "select individual_itemized_cents, committee_contributions_cents"
        " from candidate_totals where candidate_id = 'H6XX02002'",
    )
    assert individual is None and committee is None


def test_committee_money_per_candidate(built):
    rows = set(query(built, "select candidate_id, committee_contributions_cents from candidate_totals"))
    assert rows == {
        ("H6XX01001", 600000),
        ("H6XX02002", None),
        ("H6XX03003", 200000),
        ("H6XX04004", 150000),
        ("S4MI00002", None),
        ("S6XX00001", None),
    }


def test_the_gap_audit_is_zero_on_clean_filings(built):
    assert query(built, "select count(*) from member_total_gap where gap_cents != 0") == [(0,)]


def test_clean_filings_match_fec(built):
    rows = set(query(built, "select candidate_id, fec_summary_status from candidate_totals"))
    assert {status for _, status in rows} == {"matches"}


def test_rows_above_the_summary_publish_marked_as_disagreeing(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "1000.00")
    assert status_after_build(raw, tmp_path, "H6XX01001") == "filings_disagree"


def test_rows_below_the_summary_publish_marked_as_behind(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "9999.00")
    assert status_after_build(raw, tmp_path, "H6XX01001") == "behind"


def test_rows_without_a_summary_publish_marked_as_missing(tmp_path):
    raw = copy_fixtures(tmp_path)
    drop_summary_row(raw, "C90000002")
    assert status_after_build(raw, tmp_path, "H6XX01001") == "summary_missing"


def test_a_double_counted_gift_blocks_the_build(tmp_path):
    project = copy_project(tmp_path)
    model = project / "models" / "published" / "contributions.sql"
    sql = model.read_text()
    assert "select * from individual_rows\nunion all\n" in sql
    model.write_text(sql.replace(
        "select * from individual_rows\nunion all\n",
        "select * from individual_rows\nunion all\nselect * from individual_rows where amount_cents = 30000\nunion all\n",
    ))
    result = build(FIXTURES, tmp_path, project=project, select=READS)
    assert result.returncode != 0
    assert "FAIL 1 assert_published_gifts_match_raw_file" in result.stdout


def test_a_dropped_gift_blocks_the_build(tmp_path):
    project = copy_project(tmp_path)
    model = project / "models" / "published" / "contributions.sql"
    sql = model.read_text()
    assert "select * from individual_rows\n" in sql
    model.write_text(sql.replace(
        "select * from individual_rows\n", "select * from individual_rows where amount_cents != 30000\n"
    ))
    result = build(FIXTURES, tmp_path, project=project, select=READS)
    assert result.returncode != 0
    assert "FAIL 1 assert_published_gifts_match_raw_file" in result.stdout


def status_after_build(raw: Path, work_dir: Path, candidate_id: str) -> str:
    result = build(raw, work_dir, select=READS)
    assert result.returncode == 0, result.stdout
    [(status,)] = query(
        work_dir, f"select fec_summary_status from candidate_totals where candidate_id = '{candidate_id}'"
    )
    return status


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


def test_rows_thru_is_the_latest_gift_counted(built):
    [(rows_thru,)] = query(built, "select rows_thru from candidate_totals where candidate_id = 'H6XX01001'")
    assert rows_thru == date(2026, 3, 21)


def test_memos_refunds_and_candidate_money_do_not_move_rows_thru(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_dated_individual_row(raw, "15", "12312026", memo=True, source_id="4000000000000000097")
    append_dated_individual_row(raw, "22Y", "12302026", memo=False, source_id="4000000000000000098")
    append_dated_individual_row(raw, "15C", "12292026", memo=False, source_id="4000000000000000099")
    assert build(raw, tmp_path, select=READS).returncode == 0
    [(rows_thru,)] = query(tmp_path, "select rows_thru from candidate_totals where candidate_id = 'H6XX01001'")
    assert rows_thru == date(2026, 3, 21)


def test_a_gift_dated_after_the_cycle_does_not_move_rows_thru(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_dated_individual_row(raw, "15", "01013312", memo=False, source_id="4000000000000000100")
    assert build(raw, tmp_path, select=READS).returncode == 0
    [(rows_thru,)] = query(tmp_path, "select rows_thru from candidate_totals where candidate_id = 'H6XX01001'")
    assert rows_thru == date(2026, 3, 21)


def test_no_money_has_no_rows_thru(built):
    [(rows_thru,)] = query(built, "select rows_thru from candidate_totals where candidate_id = 'H6XX02002'")
    assert rows_thru is None


def append_dated_individual_row(raw: Path, transaction_type: str, mmddyyyy: str, memo: bool, source_id: str) -> None:
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    fields = indiv.read_text().splitlines()[0].split("|")
    fields[5], fields[13], fields[18], fields[20] = transaction_type, mmddyyyy, "X" if memo else "", source_id
    with indiv.open("a") as file:
        file.write("|".join(fields) + "\n")
