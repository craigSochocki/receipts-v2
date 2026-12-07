"""Every FEC file is staged for every cycle fetched, each row keeping its cycle.

The fixture world has 2024 committee files and one earmarked
individual gift beside 2026's: the older cycles feed the career
marks, and only the current cycle feeds the money tables.
"""

from datetime import date

from dbt_runner import query


def test_each_staged_committee_file_carries_both_cycles(built):
    for model in (
        "stg_fec__candidates",
        "stg_fec__committees",
        "stg_fec__linkages",
        "stg_fec__committee_contributions",
    ):
        cycles = query(built, f"select distinct cycle from {model} order by cycle")
        assert cycles == [(2024,), (2026,)], model


def test_a_committee_filed_in_two_cycles_stages_once_per_cycle(built):
    rows = query(
        built,
        "select cycle, name from stg_fec__committees where committee_id = 'C90000001' order by cycle",
    )
    assert rows == [
        (2024, "PLACEHOLDER ALEX FOR CONGRESS"),
        (2026, "PLACEHOLDER ALEX FOR CONGRESS"),
    ]


def test_an_old_independent_expenditure_keeps_its_cycle_and_source_id(built):
    rows = query(
        built,
        "select cycle, transaction_type, amount_cents, candidate_id"
        " from stg_fec__committee_contributions where source_id = '4100000000000002401'",
    )
    assert rows == [(2024, "24E", 750000, "H6XX01001")]


def test_an_old_earmark_through_aipac_stages_with_its_cycle(built):
    rows = query(
        built,
        "select cycle, transaction_type, other_id, amount_cents"
        " from stg_fec__individual_contributions where source_id = '4100000000000002402'",
    )
    assert rows == [(2024, "15E", "C00797670", 250000)]


def test_the_money_tables_read_only_the_current_cycle(built):
    assert query(built, "select count(*) from committees where committee_id = 'C90000024'") == [
        (0,)
    ]
    for old_row in ("4100000000000002401", "4100000000000002402"):
        assert query(
            built, f"select count(*) from contributions where source_id = '{old_row}'"
        ) == [(0,)]


def test_a_refund_to_a_pac_stages_with_its_cycle_filer_and_pac(built):
    rows = query(
        built,
        "select cycle, committee_id, refunded_committee_id, amount_cents, refund_date"
        " from stg_fec__committee_refunds order by cycle",
    )
    assert rows == [
        (2024, "C90000001", "C90000101", 25000, date(2024, 12, 10)),
        (2026, "C90000004", "C90000101", 50000, date(2026, 6, 30)),
    ]
