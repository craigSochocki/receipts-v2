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


def test_the_billstatus_item_joins_through_the_recorded_vote_it_claims(built):
    # The fixture Bill Status file for S. 9999 carries S.Amdt. 9998's item, whose
    # purpose is worded differently from the vote file's on purpose: the vote
    # file's stays in purpose, the Bill Status file's lands in billstatus_purpose.
    rows = query(
        built,
        "select description, billstatus_purpose, billstatus_number from amendments"
        " where amendment_key = '119-s-9998'",
    )
    assert rows == [(None, "To make a placeholder change to the placeholder program.", "9998")]


def test_no_item_claims_the_house_amendments_vote_so_it_carries_nothing(built):
    # The fixture world has no Bill Status file for H.R. 9999, so no item claims
    # the House amendment's recorded vote: its Bill Status fields stay null, and
    # the Senate item's text does not leak onto it.
    rows = query(
        built,
        "select description, billstatus_purpose, billstatus_number from amendments"
        " where amendment_key = '119-h-1'",
    )
    assert rows == [(None, None, None)]


def test_an_item_claiming_a_vote_nobody_cast_carries_its_text_nowhere(built):
    # The fixture Bill Status file also carries S.Amdt. 9997, claiming a roll the
    # fixture world never voted on: its purpose appears on no amendment.
    rows = query(
        built,
        "select count(*) from amendments where billstatus_purpose like '%no roll call%'",
    )
    assert rows == [(0,)]


def test_an_amendments_roll_calls_point_back_at_it(built):
    rows = query(
        built,
        "select roll_calls.amendment_key from roll_calls"
        " inner join amendments using (amendment_key) order by roll_calls.chamber",
    )
    assert rows == [("119-h-1",), ("119-s-9998",)]
