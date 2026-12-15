"""Independent expenditures: FEC's itemized file for 2026, pas2's 24E and 24A rows before it."""

from datetime import date

from dbt_runner import query

COLUMNS = (
    "cycle, spender_committee_id, spender_is_party, candidate_id, stance, election, amount_cents,"
    " expenditure_date, source_file"
)


def spending(built, where: str) -> list[tuple]:
    return query(built, f"select {COLUMNS} from outside_spending where {where} order by amount_cents")


def test_an_original_and_its_amendment_count_once_at_the_amended_amount(built):
    rows = spending(built, "spender_committee_id = 'C90000201' and candidate_id = 'H6XX01001'")
    assert rows == [
        (2026, "C90000201", False, "H6XX01001", "support", "general", 125000, date(2026, 10, 2), "ie")
    ]


def test_a_transaction_id_reused_in_another_filing_is_its_own_expenditure(built):
    rows = spending(built, "candidate_id = 'H6XX02002' and cycle = 2026")
    assert rows == [
        (2026, "C90000201", False, "H6XX02002", "oppose", "primary", 50000, date(2026, 8, 3), "ie")
    ]


def test_a_row_with_no_candidate_id_that_fits_no_single_candidate_is_kept_out_and_counted(built):
    assert query(built, "select count(*) from outside_spending where candidate_id is null") == [(0,)]
    # 3000004's first name fits nobody in MI-04; 3000008 gives no first name and two MI-01 candidates share its last.
    assert query(built, "select file_number, amount_cents, reason from outside_spending_unplaced order by 1") == [
        ("3000004", 30000, "no candidate ID, and no single candidate fits its name and race"),
        ("3000008", 10000, "no candidate ID, and no single candidate fits its name and race"),
    ]


def test_a_row_with_no_candidate_id_is_placed_when_one_candidate_fits_its_name_and_race(built):
    rows = query(
        built,
        "select file_number, candidate_id, candidate_matched_by from outside_spending"
        " where spender_committee_id = 'C90000401' order by file_number",
    )
    assert rows == [("3000006", "H6XX03003", "name and race"), ("3000007", "H6XX01001", "name and race")]


def test_a_row_the_spender_filed_with_a_candidate_id_says_so(built):
    assert query(
        built, "select distinct candidate_matched_by from outside_spending where spender_committee_id <> 'C90000401'"
    ) == [("filed",)]


def test_a_party_committee_is_marked_as_one(built):
    assert spending(built, "spender_committee_id = 'C90000301'") == [
        (2026, "C90000301", True, "H6XX01001", "support", "general", 40000, date(2026, 10, 12), "ie")
    ]


def test_an_older_cycle_comes_from_pas2_with_its_source_id(built):
    rows = query(
        built,
        f"select {COLUMNS}, source_id from outside_spending"
        " where source_id = '4100000000000002401'",
    )
    assert rows == [
        (
            2024,
            "C90000024",
            False,
            "H6XX01001",
            "support",
            "general",
            750000,
            date(2024, 10, 1),
            "pas2",
            "4100000000000002401",
        )
    ]


def test_each_spender_is_checked_against_its_pas2_rows(built):
    rows = query(
        built,
        "select spender_committee_id, itemized_cents, pas2_cents, status"
        " from outside_spending_gap order by spender_committee_id",
    )
    assert rows == [
        ("C90000101", 0, 99900, "differs"),
        ("C90000201", 175000, 175000, "matches"),
        ("C90000301", 40000, 0, "differs"),
        ("C90000401", 35000, 0, "differs"),
    ]


def test_a_paper_filing_with_no_fec_file_number_still_counts(built):
    rows = query(
        built,
        "select cycle, amount_cents, file_number, image_number from outside_spending"
        " where source_id = '4100000000000002403'",
    )
    assert rows == [(2024, 20000, None, "80031514522")]
