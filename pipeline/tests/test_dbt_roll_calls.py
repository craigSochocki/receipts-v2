"""Votes plan Task 6, PR 2: the published roll_calls and votes tables, from the fixture world's three roll calls
per chamber (placeholder bill H.R. 9999 in the House, S. 9999 in the Senate)."""

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt

ROLL_002 = "https://clerk.house.gov/evs/2026/roll002.xml"


def test_a_house_passage_publishes_with_its_kind_bill_and_the_files_totals(built):
    [row] = query(
        built,
        "select swipe_kind, bill_key, document, title, yea, nay, present, not_voting, source_url"
        " from roll_calls where chamber = 'H' and roll_number = 2",
    )
    assert row == (
        "passage",
        "119-hr-9999",
        "H R 9999",
        "Placeholder Act of 2026",
        1,
        1,
        0,
        0,
        ROLL_002,
    )


def test_a_senate_amendment_vote_publishes_with_its_amendment_key_and_the_bill_it_names(built):
    [row] = query(
        built,
        "select swipe_kind, bill_key, document, amendment_key, not_voting"
        " from roll_calls where chamber = 'S' and roll_number = 3",
    )
    assert row == ("amendment", "119-s-9999", "S. 9999", "119-s-9998", 1)


def test_a_house_amendment_vote_publishes_with_its_amendment_key(built):
    [(key,)] = query(
        built, "select amendment_key from roll_calls where chamber = 'H' and roll_number = 3"
    )
    assert key == "119-h-1"


def test_a_vote_that_is_not_on_an_amendment_has_no_amendment_key(built):
    [(key,)] = query(
        built, "select amendment_key from roll_calls where chamber = 'H' and roll_number = 2"
    )
    assert key is None


def test_a_roll_call_the_rule_does_not_count_publishes_with_no_kind(built):
    [(kind,)] = query(
        built, "select swipe_kind from roll_calls where chamber = 'H' and roll_number = 1"
    )
    assert kind is None


def test_every_roll_call_is_published_once(built):
    [(rows, distinct)] = query(
        built,
        "select count(*), count(distinct chamber || congress || session || roll_number)"
        " from roll_calls",
    )
    assert rows == distinct == 6


def test_votes_read_each_position_to_yes_no_present_or_not_voting_and_keep_the_word_filed(built):
    rows = query(
        built,
        "select bioguide_id, position, position_as_filed from votes"
        " where chamber = 'S' and roll_number = 3 order by member_id",
    )
    assert rows == [
        ("P000002", "yes", "Yea"),
        ("P000003", "not_voting", "Not Voting"),
        ("P000004", "no", "Nay"),
    ]


def test_a_house_aye_reads_yes_and_no_reads_no(built):
    rows = query(
        built,
        "select position, position_as_filed from votes where chamber = 'H' and roll_number = 3"
        " order by position",
    )
    assert rows == [("no", "No"), ("yes", "Aye")]


def test_votes_on_roll_calls_the_rule_does_not_count_are_published_since_step_3(built):
    [(rows,)] = query(built, "select count(*) from votes where roll_number = 1 and chamber = 'H'")
    assert rows == 2


def test_a_position_that_is_none_of_the_four_words_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    roll.write_text(roll.read_text().replace("<vote>Nay</vote>", "<vote>Maybe</vote>"))
    result = build(raw, tmp_path / "work")
    assert result.returncode != 0
    assert "assert_vote_positions_recognized" in result.stdout


def test_roll_calls_publish_the_precise_kind_beside_the_swipe_kind(built):
    rows = query(
        built,
        "select chamber, roll_number, roll_call_kind from roll_calls order by chamber, roll_number",
    )
    assert rows == [
        ("H", 1, "other"),  # Call of the House
        ("H", 2, "passage"),
        ("H", 3, "amendment"),
        ("S", 1, "passage"),
        ("S", 2, "other"),  # a nomination
        ("S", 3, "amendment"),
    ]
