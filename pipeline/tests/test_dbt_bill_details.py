"""BILLS_MODEL.md step 2: bill_details, the GovInfo Bill Status record, from the fixture world's one record
(placeholder S. 9999). A bill with no record is unfetched, not missing from bills."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_a_fetched_bill_publishes_its_record_under_the_identity_key(built):
    [row] = query(built, "select bill_key, congress, bill_type, bill_number from bill_details")
    assert row == ("119-s-9999", 119, "s", 9999)


def test_a_bill_has_a_title_and_its_two_addresses(built):
    [row] = query(built, "select title, congressgov_url, source_url from bill_details")
    assert all(row)


def test_an_unfetched_bill_is_in_bills_and_not_in_bill_details(built):
    rows = query(
        built,
        "select bill_key from bills where bill_key not in (select bill_key from bill_details)",
    )
    assert rows == [("119-hr-9999",)]
