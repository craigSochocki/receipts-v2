import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_amounts_are_exact_cents(built):
    rows = query(
        built,
        "select amount_cents from stg_fec__individual_contributions"
        " where committee_id = 'C90000001' order by amount_cents",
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
    assert query(built, "select count(*) from stg_fec__individual_contributions") == [(6,)]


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
    assert (committee_id, cents, str(end_date)) == ("C90000001", 240050, "2026-03-31")
