"""The congress-legislators roster, staged one row per member term (placeholder members)."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt

TERM_COLUMNS = (
    "bioguide_id, fec_candidate_ids, full_name, chamber, state, district, senate_class,"
    " party, caucus, how, cast(term_start as varchar), cast(term_end as varchar)"
)


def term(built, bioguide_id: str, term_start: str) -> tuple:
    [row] = query(
        built,
        f"select {TERM_COLUMNS} from stg_legislators__terms"
        f" where bioguide_id = '{bioguide_id}' and term_start = '{term_start}'",
    )
    return row


def test_every_term_of_a_member_is_a_row(built):
    rows = query(built, "select count(*) from stg_legislators__terms where bioguide_id = 'P000001'")
    assert rows == [(2,)]


def test_a_house_member_has_a_district_and_no_class(built):
    assert term(built, "P000001", "2025-01-03") == (
        "P000001", ["H6XX01001"], "Alex Placeholder", "H", "XX", "01", None,
        "Democrat", None, None, "2025-01-03", "2027-01-03",
    )


def test_senators_of_each_class_keep_every_fec_id(built):
    classes = query(
        built,
        "select bioguide_id, senate_class, fec_candidate_ids from stg_legislators__terms"
        " where chamber = 'S' and how is null order by senate_class",
    )
    assert classes == [
        ("P000002", 1, ["S0XX00011"]),
        ("P000003", 2, ["H2XX02002", "S0XX00022"]),
        ("P000004", 3, ["S0YY00033"]),
    ]


def test_an_appointee_keeps_how_and_the_end_of_the_appointment(built):
    row = term(built, "P000005", "2025-01-21")
    assert (row[1], row[9], row[11]) == ([], "appointment", "2026-11-03")


def test_an_independent_keeps_party_as_filed_and_notes_the_caucus(built):
    row = term(built, "P000002", "2025-01-03")
    assert (row[7], row[8]) == ("Independent", "Democrat")


def test_a_member_who_left_is_staged_from_the_historical_roster(built):
    rows = query(
        built,
        "select roster, chamber, state, district, cast(term_end as varchar)"
        " from stg_legislators__terms where bioguide_id = 'P000009'",
    )
    assert rows == [("historical", "H", "XX", "02", "2026-02-01")]
    assert query(built, "select distinct roster from stg_legislators__terms where bioguide_id = 'P000001'") == [
        ("current",)
    ]
