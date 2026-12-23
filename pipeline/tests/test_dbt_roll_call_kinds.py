"""Votes plan Task 6: which roll calls the swipe rule counts, tested on the wordings the House and Senate print.

Each case is one roll call in a world with no members: (chamber, question, Senate vote title, document, expected kind).
The wordings are real ones from the 115th to 119th Congress's files; the documents are placeholders.
"""

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt

HOUSE = """<?xml version="1.0" encoding="UTF-8"?>
<rollcall-vote><vote-metadata><majority>R</majority><congress>119</congress><session>2nd</session>
<chamber>U.S. House of Representatives</chamber><rollcall-num>{roll}</rollcall-num><legis-num>{document}</legis-num>
<vote-question>{question}</vote-question><vote-type>YEA-AND-NAY</vote-type><vote-result>Passed</vote-result>
<action-date>7-Jan-2026</action-date><action-time time-etz="15:40">3:40 PM</action-time>
<vote-desc>{desc}</vote-desc><vote-totals><totals-by-vote><total-stub>Totals</total-stub><yea-total>0</yea-total>
<nay-total>0</nay-total><present-total>0</present-total><not-voting-total>0</not-voting-total></totals-by-vote>
</vote-totals></vote-metadata><vote-data></vote-data></rollcall-vote>
"""
SENATE = """<?xml version="1.0" encoding="UTF-8"?>
<roll_call_vote><congress>119</congress><session>2</session><congress_year>2026</congress_year>
<vote_number>{roll:05d}</vote_number><vote_date>January 9, 2026, 03:45 PM</vote_date>
<modify_date>January 12, 2026, 09:00 AM</modify_date><question>{question}</question>
<vote_title>{title}</vote_title><majority_requirement>1/2</majority_requirement><vote_result>Agreed to</vote_result>
<document><document_name>{document}</document_name></document>
<amendment><amendment_number></amendment_number><amendment_to_document_number>{amends}</amendment_to_document_number><amendment_purpose></amendment_purpose></amendment>
<count><yeas>0</yeas><nays>0</nays><present>0</present><absent>0</absent></count><members></members></roll_call_vote>
"""

H, S = "H", "S"
HOUSE_CASES = [
    (H, "On Passage", "H R 9999", "passage"),
    (H, "On Motion to Suspend the Rules and Pass", "S 162", "passage"),
    (H, "On Motion to Suspend the Rules and Pass, as Amended", "H R 185", "passage"),
    (H, "On Motion to Suspend the Rules and Pass Certain Bills", "MOTION", None),
    (H, "On Motion to Suspend the Rules and Agree", "H RES 1299", None),
    (H, "On Motion to Suspend the Rules and Agree, as Amended", "H CON RES 7", None),
    (H, "On Agreeing to the Resolution", "H RES 1679", None),
    (H, "On Motion to Concur in the Senate Amendment", "H R 2347", "concur"),
    (H, "On Motion to Concur in the Senate Amendment with an Amendment", "H R 5009", "concur"),
    (H, "On Motion to Suspend the Rules and Concur in the Senate Amendment", "H R 7213", "concur"),
    (
        H,
        "On Motion to Concur in the Senate Adt to the House Adt to the Senate Adt",
        "H R 2617",
        "concur",
    ),
    (
        H,
        "On Concurring in the Senate Amdt with Amdt Specified in Section 4(a) of H. Res. 811",
        "H R 550",
        "concur",
    ),
    (
        H,
        "On Motion to Disagree to the Senate Amendments and Request a Conference",
        "H R 6172",
        None,
    ),
    (H, "On Agreeing to the Conference Report", "H R 6395", "conference_report"),
    (
        H,
        "On Motion to Suspend the Rules and Agree to the Conference Report",
        "H R 2670",
        "conference_report",
    ),
    (H, "On Motion to Recommit Conference Report with Instructions", "H R 1", None),
    (
        H,
        "Passage, Objections of the President To The Contrary Notwithstanding",
        "H R 504",
        "veto_override",
    ),
    (
        H,
        "On Passage, Objections of the President to the Contrary Notwithstanding",
        "H R 6395",
        "veto_override",
    ),
    (H, "Passage, Objections of the President Not Withstanding", "H J RES 76", "veto_override"),
    (H, "On Agreeing to the Amendment", "H R 8800", "amendment"),
    (H, "On Agreeing to the Amendment, as Modified", "H R 7567", "amendment"),
    (H, "On Agreeing to the Buck of Colorado Amendment to the Title", "H R 6172", "amendment"),
    (H, "On Agreeing to the Amendment", "H RES 1175", None),
    (H, "On Ordering the Previous Question", "H RES 1679", None),
    (H, "On Motion to Recommit", "H R 9436", None),
    (H, "On Approving the Journal", "JOURNAL", None),
    (H, "On Agreeing to Article I of the Resolution", "H RES 755", None),
    (H, "On Retaining Title I", "H R 7910", None),
]
SENATE_CASES = [
    (S, "On Passage of the Bill", "A bill", "H.R. 2347", "passage"),
    (S, "On the Joint Resolution", "S.J.Res. 210", "S.J.Res. 210", "passage"),
    (S, "On the Joint Resolution", "H. J. Res. 7", "H.J.Res. 7", "passage"),
    (S, "On the Joint Resolution", "En Bloc: S.J.Res. 1, 2, and 3", "S.J.Res. 1", None),
    (S, "On the Conference Report", "A report", "H.R. 2670", "conference_report"),
    (S, "On Overriding the Veto", "A veto", "S.J.Res. 38", "veto_override"),
    (S, "On the Motion", "Motion to Concur in the House Amendment to S. 7", "S. 7", "concur"),
    (
        S,
        "On the Motion",
        "Motion to Concur in the House Amdt. to the Senate Amdt. to H.R. 9",
        "H.R. 9",
        "concur",
    ),
    (
        S,
        "On the Motion",
        "Senate Concurs in the House Amendment to the Senate Amendment to H.R. 9",
        "H.R. 9",
        "concur",
    ),
    (
        S,
        "On the Motion",
        "Motion to Waive All Applicable Budgetary Discipline Re: The Motion to Concur",
        "H.R. 9",
        None,
    ),
    (S, "On the Motion", "Motion to Commit H.R. 9 to the Committee on Finance", "H.R. 9", None),
    (S, "On the Motion", "Motion to Insist on the Senate Amendment to H.R. 9", "H.R. 9", None),
    (S, "On the Amendment", "Paul Amdt. No. 5", "S. 316", "amendment"),
    (S, "On the Amendment", "Lee Amdt. No. 6", "", "amendment"),
    (S, "On the Amendment", "Paul Amdt. No. 7", "S.Res. 9", None),
    (S, "On the Cloture Motion", "A motion", "S. 316", None),
    (S, "On the Nomination", "A nomination", "PN1272-11", None),
    (S, "On the Resolution", "A resolution", "S.Res. 9", None),
    (S, "On the Concurrent Resolution", "A resolution", "H.Con.Res. 93", None),
    (S, "On the Motion to Proceed", "A motion", "S. 316", None),
]


# roll_call_kind cases (bills remodel step 3, PR 1): (chamber, question, Senate title or House vote-desc,
# document, expected roll_call_kind). Wordings are the ones the files print; the House rule case is told from
# any other resolution only by its vote-desc, and a House motion to table names what it tables only in prose
# the patterns do not read, so it stays other.
HOUSE_KIND_CASES = [
    (H, "On Ordering the Previous Question", "Placeholder", "H RES 1679", "previous_question"),
    (H, "On Motion to Recommit", "Placeholder", "H R 9436", "recommit"),
    (H, "On Motion to Recommit with Instructions", "Placeholder", "H R 1", "recommit"),
    (H, "On Agreeing to the Resolution", "Providing for consideration of the bill (H.R. 9999)", "H RES 123", "rule"),
    (H, "On Agreeing to the Resolution", "Placeholder", "H RES 124", "other"),
    (H, "On Motion to Table", "Placeholder", "H R 9999", "other"),
    (H, "Election of the Speaker", "Placeholder", "", "other"),
]
SENATE_KIND_CASES = [
    (S, "On the Cloture Motion", "Motion to Invoke Cloture on H.R. 9999", "H.R. 9999", "cloture_passage"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture on the Motion to Proceed to H.R. 9999", "H.R. 9999", "cloture_proceed"),
    (S, "On Cloture on the Motion to Proceed", "Upon Reconsideration, Motion to Invoke Cloture on the Motion to Proceed to S. 4784", "S. 4784", "cloture_proceed"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Motion to Concur in the House Amendments to S. 4668", "S. 4668", "cloture_passage"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture on Amendment No. 2360 to H.R. 9999", "H.R. 9999", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture on the Nomination of Placeholder", "PN999", "other"),
    (S, "On the Motion to Table", "Motion to Table Amendment No. 2360", "H.R. 9999", "table_amendment"),
    (S, "On the Motion to Table", "Motion to Table H.R. 9999", "H.R. 9999", "table_bill"),
    (S, "On the Motion to Table", "Motion to Table the Motion to Proceed to H.R. 9999", "H.R. 9999", "other"),
    (S, "On the Motion", "Motion to Recommit H.R. 9999 to the Committee on Finance", "H.R. 9999", "recommit"),
    (S, "On the Motion", "Motion to Commit H.R. 9 to the Committee on Finance", "H.R. 9", "other"),
    (S, "On the Nomination", "A nomination", "PN1272-11", "other"),
    # The Senate's files say "Amdt." far more often than "Amendment". Titles below are ones it printed, renumbered.
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Collins Amdt. No. 6732 to H.R. 9999", "H.R. 9999", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture Re: Amdt. No. 4308", "H.R. 9999", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture on Husted Amdt. No. 4732", "S. 1383", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Tuberville Amdt. No. 4421 to the Motion to Concur in the House Amendment to S. 1383 with Amendment", "S. 1383", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Schumer Motion to Suspend the Rules re: TSA Funding", "S. 1383", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Motion to Suspend the rules under Rule V Re: Amdt No 1092", "H.R. 9999", "other"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: H.R. 5371, As Amended", "H.R. 5371", "cloture_passage"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Motion to Concur in the House Amdt to the Senate Amdt to H.R. 815", "H.R. 815", "cloture_passage"),
    (S, "On the Cloture Motion", "Motion to Invoke Cloture: Motion to Concur in the House Amendment to the Senate Amendment to H.R. 7776 with the Manchin Amendment No. 6513", "H.R. 7776", "cloture_passage"),
    (S, "On the Motion to Table", "Motion to Table Lee Amdt. No. 4236", "H.R. 7148", "table_amendment"),
    (S, "On the Motion to Table", "Motion to Table Amdt. No. 2893", "H.R. 4", "table_amendment"),
    (S, "On the Motion to Table", "Baldwin Motion to Table Amdt. No. 3947", "H.R. 5371", "table_amendment"),
    (S, "On the Motion to Table", "Budd Motion to Table Schumer Amdt No. 1794", "H.R. 2882", "table_amendment"),
    (S, "On the Motion to Table", "Motion to Table: Amdt. No. 5100", "S. 2938", "table_amendment"),
    (S, "On the Motion to Table", "Motion to Table the Motion to Concur in the House Amdt to the Senate Amdt to H.R. 2882 with Johnson Amdt No. 1706", "H.R. 2882", "other"),
    (S, "On the Motion to Table", "Motion to Table the Motion to Refer H.R. 601 to the Committee on Appropriations with Instructions to Report Back Forthwith with Amdt. No. 816", "H.R. 601", "other"),
]

# The tables these tests read; their builds make only these and what feeds them.
READS = ("+roll_call_kinds",)


@pytest.fixture(scope="module")
def kinds(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("kinds")
    raw = copy_fixtures(tmp_path)
    for roll, (_, question, document, _) in enumerate(HOUSE_CASES, start=100):
        (raw / "2026" / "house_votes" / "2026" / f"roll{roll}.xml").write_text(
            HOUSE.format(roll=roll, question=question, document=document, desc="Placeholder")
        )
    for roll, (_, question, title, document, _) in enumerate(SENATE_CASES, start=100):
        (raw / "2026" / "senate_votes" / "119_2" / f"vote_119_2_{roll:05d}.xml").write_text(
            SENATE.format(roll=roll, question=question, title=title, document=document, amends="")
        )
    for roll, (_, question, desc, document, _) in enumerate(HOUSE_KIND_CASES, start=300):
        (raw / "2026" / "house_votes" / "2026" / f"roll{roll}.xml").write_text(
            HOUSE.format(roll=roll, question=question, document=document, desc=desc)
        )
    for roll, (_, question, title, document, _) in enumerate(SENATE_KIND_CASES, start=400):
        (raw / "2026" / "senate_votes" / "119_2" / f"vote_119_2_{roll:05d}.xml").write_text(
            SENATE.format(roll=roll, question=question, title=title, document=document, amends="")
        )
    (raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00200.xml").write_text(
        SENATE.format(
            roll=200, question="On the Amendment", title="Placeholder Amdt. No. 9997",
            document="", amends="H.R. 9999",
        )
    )
    work = tmp_path / "work"
    result = build(raw, work, select=READS)
    assert result.returncode == 0, result.stdout
    rows = query(
        work,
        "select chamber, roll_number, swipe_kind, bill_key, roll_call_kind from roll_call_kinds where roll_number >= 100",
    )
    return {(chamber, roll): (kind, key, roll_kind) for chamber, roll, kind, key, roll_kind in rows}


@pytest.mark.parametrize("roll, case", list(enumerate(HOUSE_CASES, start=100)))
def test_a_house_wording_is_in_or_out_as_decided(kinds, roll, case):
    _, question, _, expected = case
    assert kinds[("H", roll)][0] == expected, question


@pytest.mark.parametrize("roll, case", list(enumerate(SENATE_CASES, start=100)))
def test_a_senate_wording_is_in_or_out_as_decided(kinds, roll, case):
    _, question, title, _, expected = case
    assert kinds[("S", roll)][0] == expected, f"{question}: {title}"


def test_a_roll_call_on_a_bill_carries_the_bill_key(kinds):
    assert kinds[("H", 100)] == ("passage", "119-hr-9999", "passage")
    assert kinds[("S", 101)] == ("passage", "119-sjres-210", "passage")


def test_an_amendment_vote_whose_bill_the_file_does_not_name_stays_in_without_a_key(kinds):
    assert kinds[("S", 113)] == ("amendment", None, "amendment")


def test_a_senate_amendment_vote_keys_to_the_bill_it_amends(kinds):
    assert kinds[("S", 200)] == ("amendment", "119-hr-9999", "amendment")


@pytest.mark.parametrize("roll, case", list(enumerate(HOUSE_KIND_CASES, start=300)))
def test_a_house_procedural_wording_gets_its_roll_call_kind(kinds, roll, case):
    _, question, _, _, expected = case
    assert kinds[("H", roll)][2] == expected, question
    assert kinds[("H", roll)][0] is None, question


@pytest.mark.parametrize("roll, case", list(enumerate(SENATE_KIND_CASES, start=400)))
def test_a_senate_procedural_wording_gets_its_roll_call_kind(kinds, roll, case):
    _, question, title, _, expected = case
    assert kinds[("S", roll)][2] == expected, f"{question}: {title}"
    assert kinds[("S", roll)][0] is None, f"{question}: {title}"
