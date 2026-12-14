"""Statements that name a bill number, the promise finder's reading list. Fixture data is placeholder."""

from dbt_runner import query


def test_a_statement_naming_a_bill_number_is_a_candidate(built):
    rows = query(built, "select candidate_id, number_as_written, bill_type, bill_number from promise_candidates")
    assert rows == [("H6XX01001", "H.R. 0000", "hr", 0)]
