"""Every FEC file is staged for every cycle fetched, each row keeping its cycle.

The fixture world has 2024 committee files beside 2026's: the older
cycles feed the career marks, and only the current cycle feeds the
money tables.
"""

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


def test_the_current_cycle_files_are_the_only_ones_with_individual_gifts(built):
    assert query(built, "select distinct cycle from stg_fec__individual_contributions") == [(2026,)]


def test_the_money_tables_read_only_the_current_cycle(built):
    assert query(built, "select count(*) from committees where committee_id = 'C90000024'") == [
        (0,)
    ]
    assert query(
        built, "select count(*) from contributions where source_id = '4100000000000002401'"
    ) == [(0,)]
