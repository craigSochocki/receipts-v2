"""procedural_votes: the bill each procedural roll call was on, which way a yes pointed, and whether it carried.

The rule and cloture wordings are the ones the House and Senate printed in December 2026.
"""

import pytest
from dbt_runner import build, copy_fixtures, query
from test_dbt_roll_call_kinds import HOUSE, SENATE

pytestmark = pytest.mark.dbt

# (question, vote-desc, document, result)
HOUSE_ROLLS = {
    360: ("On Ordering the Previous Question", "Providing for consideration of the bill (S. 4668) Protect College Sports Act", "H RES 1698", "Passed"),
    361: ("On Agreeing to the Resolution", "Providing for consideration of the bill (S. 4668) Protect College Sports Act", "H RES 1698", "Passed"),
    362: (
        "On Agreeing to the Resolution",
        "Providing for consideration of the bill (H.R. 11244) Defense Act, and providing for disposition of the"
        + " Senate amendment to the bill (H.R. 2306) The Adams Memorial Act",
        "H RES 1699", "Failed",
    ),
    363: ("On Ordering the Previous Question", "Placeholder", "H RES 1699", "Passed"),
    364: ("On Motion to Recommit", "Placeholder", "H R 9436", "Failed"),
    365: ("On Ordering the Previous Question", "Placeholder", "H RES 1700", "Passed"),
    366: ("On Agreeing to the Resolution", "Providing for consideration of the joint resolution (H.J. Res. 152) Placeholder", "H RES 1701", "Passed"),
    367: ("On Passage", "Placeholder", "H R 9436", "Passed"),
}
# (question, title, document, result)
SENATE_ROLLS = {
    340: ("On Cloture on the Motion to Proceed", "Upon Reconsideration, Motion to Invoke Cloture on the Motion to Proceed to S. 4784", "S. 4784", "Cloture on the Motion to Proceed Rejected"),
    341: ("On the Cloture Motion", "Motion to Invoke Cloture on S. 4784", "S. 4784", "Cloture Motion Agreed to"),
    342: ("On the Motion to Table", "Motion to Table S. 4784", "S. 4784", "Motion to Table Failed"),
    343: ("On the Motion to Table", "Motion to Table Amendment No. 2360", "S. 4784", "Motion to Table Agreed to"),
}


@pytest.fixture(scope="module")
def rows(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("procedural")
    raw = copy_fixtures(tmp_path)
    for roll, (question, desc, document, result) in HOUSE_ROLLS.items():
        xml = HOUSE.format(roll=roll, question=question, document=document, desc=desc)
        (raw / "2026" / "house_votes" / "2026" / f"roll{roll}.xml").write_text(
            xml.replace("<vote-result>Passed<", f"<vote-result>{result}<")
        )
    for roll, (question, title, document, result) in SENATE_ROLLS.items():
        xml = SENATE.format(roll=roll, question=question, title=title, document=document, amends="")
        (raw / "2026" / "senate_votes" / "119_2" / f"vote_119_2_{roll:05d}.xml").write_text(
            xml.replace("<vote_result>Agreed to<", f"<vote_result>{result}<")
        )
    work = tmp_path / "work"
    result = build(raw, work, select=("+procedural_votes",))
    assert result.returncode == 0, result.stdout
    found: dict = {}
    for chamber, roll, bill, yes_is, carried in query(
        work, "select chamber, roll_number, bill_key, yes_is, carried from procedural_votes where roll_number >= 340"
    ):
        found.setdefault((chamber, roll), set()).add((bill, yes_is, carried))
    return found


def test_a_rule_and_its_previous_question_are_on_the_bill_the_rule_names(rows):
    assert rows[("H", 361)] == {("119-s-4668", "for", True)}
    assert rows[("H", 360)] == {("119-s-4668", "for", True)}
    assert rows[("H", 366)] == {("119-hjres-152", "for", True)}


def test_a_rule_that_names_two_bills_is_on_both(rows):
    assert rows[("H", 362)] == {("119-hr-11244", "for", False), ("119-hr-2306", "for", False)}


def test_a_previous_question_that_names_no_bill_takes_them_from_its_rule(rows):
    assert rows[("H", 363)] == {("119-hr-11244", "for", True), ("119-hr-2306", "for", True)}


def test_a_previous_question_with_no_bill_anywhere_is_left_out(rows):
    assert ("H", 365) not in rows


def test_yes_on_recommitting_or_tabling_the_bill_is_against_it(rows):
    assert rows[("H", 364)] == {("119-hr-9436", "against", False)}
    assert rows[("S", 342)] == {("119-s-4784", "against", False)}


def test_yes_on_cloture_is_for_the_bill(rows):
    assert rows[("S", 340)] == {("119-s-4784", "for", False)}
    assert rows[("S", 341)] == {("119-s-4784", "for", True)}


def test_tabling_an_amendment_says_nothing_about_the_bill(rows):
    assert rows[("S", 343)] == {("119-s-4784", None, True)}


def test_a_final_vote_is_not_procedural(rows):
    assert ("H", 367) not in rows
