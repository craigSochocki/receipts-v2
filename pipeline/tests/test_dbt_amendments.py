"""BILLS_MODEL.md step 1: amendments as their own published table, from the fixture world's two amendment
votes (Senate S.Amdt. 9998 on S. 9999, House amendment 1 on H.R. 9999)."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_each_amendment_a_counted_vote_was_on_is_published_once(built):
    rows = query(
        built,
        "select amendment_key, congress, chamber, amendment_number, bill_key, author, purpose"
        " from amendments order by amendment_key",
    )
    assert rows == [
        ("119-h-1", 119, "H", "1", "119-hr-9999", "Placeholder of XX Amendment No. 1", None),
        ("119-s-9998", 119, "S", "9998", "119-s-9999", None, "To make a placeholder change."),
    ]


def test_an_amendments_roll_calls_point_back_at_it(built):
    rows = query(
        built,
        "select roll_calls.amendment_key from roll_calls"
        " inner join amendments using (amendment_key) order by roll_calls.chamber",
    )
    assert rows == [("119-h-1",), ("119-s-9998",)]
