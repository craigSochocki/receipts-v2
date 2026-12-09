"""Votes plan Task 6, PR 3: the published bills table, from the fixture world's one Bill Status record
(placeholder S. 9999)."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_a_bill_publishes_under_the_key_roll_calls_use(built):
    [row] = query(built, "select bill_key, congress, bill_type, bill_number from bills")
    assert row == ("119-s-9999", 119, "s", 9999)


def test_every_bill_roll_calls_name_is_a_published_bill_key_in_the_fixture_world(built):
    missing = query(
        built,
        "select distinct bill_key from roll_calls where chamber = 'S' and bill_key is not null"
        " and bill_key not in (select bill_key from bills)",
    )
    assert missing == []


def test_a_bill_has_a_title_and_its_two_addresses(built):
    [row] = query(built, "select title, congressgov_url, source_url from bills")
    assert all(row)
