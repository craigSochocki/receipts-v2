"""BILLS_MODEL.md step 2: bills as identity, built from the vote files themselves. The fixture world names
two bills (H.R. 9999 in the House, S. 9999 in the Senate); only S. 9999 has a GovInfo record, and identity
does not care."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_every_bill_a_roll_call_names_is_published_with_its_key_read_apart(built):
    rows = query(
        built, "select bill_key, congress, bill_type, bill_number from bills order by bill_key"
    )
    assert rows == [("119-hr-9999", 119, "hr", 9999), ("119-s-9999", 119, "s", 9999)]


def test_every_roll_calls_bill_key_resolves_to_a_bill(built):
    missing = query(
        built,
        "select distinct bill_key from roll_calls where bill_key is not null"
        " and bill_key not in (select bill_key from bills)",
    )
    assert missing == []


def test_the_title_is_the_one_on_the_newest_final_roll_call_not_an_amendment_votes(built):
    rows = query(built, "select bill_key, title_as_printed from bills order by bill_key")
    assert rows == [
        ("119-hr-9999", "Placeholder Act of 2026"),
        ("119-s-9999", "Placeholder Act of 2026"),
    ]
