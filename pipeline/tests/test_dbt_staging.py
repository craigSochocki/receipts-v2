import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_amounts_are_exact_cents(built):
    rows = query(
        built,
        "select amount_cents from stg_fec__individual_contributions"
        " where committee_id = 'C90000001' and cycle = 2026 order by amount_cents",
    )
    assert [r[0] for r in rows] == [-10000, 50000, 250050]


def test_a_quote_in_a_name_is_data(built):
    [(name,)] = query(
        built,
        "select contributor_name from stg_fec__individual_contributions"
        " where contributor_name like 'O%BRIEN%'",
    )
    assert name == 'O"BRIEN, PAT'


def test_staging_keeps_every_row(built):
    count = "select count(*) from stg_fec__individual_contributions where cycle = 2026"
    assert query(built, count) == [(8,)]


def test_memo_rows_are_flagged(built):
    rows = query(built, "select source_id from stg_fec__individual_contributions where is_memo")
    assert rows == [("4000000000000000003",)]


def test_committee_summary_reads_fec_header(built):
    rows = query(
        built,
        "select committee_id, individual_itemized_cents, coverage_end_date"
        " from stg_fec__committee_summaries where committee_id = 'C90000001'",
    )
    [(committee_id, cents, end_date)] = rows
    assert (committee_id, cents, str(end_date)) == ("C90000001", 250050, "2026-03-31")


def test_a_summary_repeated_per_candidate_id_is_one_row(built):
    rows = query(
        built,
        "select individual_itemized_cents from stg_fec__committee_summaries where committee_id = 'C90000006'",
    )
    assert rows == [(40000,)]


def test_two_different_cycle_to_date_summaries_block_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    summary = raw / "2026" / "committee_summary" / "committee_summary_2026.csv"
    casey = next(line for line in summary.read_text().splitlines() if ",C90000004," in line)
    with summary.open("a") as file:
        file.write(casey.replace(",20260331,,,0,", ",20260331,,,1,") + "\n")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "unique_stg_fec__committee_summaries_committee_id" in result.stdout
