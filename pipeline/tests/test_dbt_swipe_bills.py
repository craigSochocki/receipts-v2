"""Votes plan Task 7: the swipe rule's ranking, on bills built here (the fixture world's own 9999 bills have no funder
and stay out). One funder, PLACEHOLDER CORPORATION (sponsor of the fixture PAC C90000101), lobbies on every bill
named in its filings."""

import json

import pytest
from dbt_runner import DBT_PROJECT, copy_fixtures, install_packages, query, run_dbt

pytestmark = pytest.mark.dbt

HOUSE = """<?xml version="1.0" encoding="UTF-8"?>
<rollcall-vote><vote-metadata><majority>R</majority><congress>{congress}</congress><session>{session}</session>
<chamber>U.S. House of Representatives</chamber><rollcall-num>{roll}</rollcall-num><legis-num>{document}</legis-num>
<vote-question>{question}</vote-question><vote-type>YEA-AND-NAY</vote-type><vote-result>Passed</vote-result>
<action-date>{date}</action-date><action-time time-etz="15:40">3:40 PM</action-time>
<vote-desc>Placeholder</vote-desc><vote-totals><totals-by-vote><total-stub>Totals</total-stub><yea-total>{yea}</yea-total>
<nay-total>{nay}</nay-total><present-total>0</present-total><not-voting-total>0</not-voting-total></totals-by-vote>
</vote-totals></vote-metadata><vote-data></vote-data></rollcall-vote>
"""
SENATE = """<?xml version="1.0" encoding="UTF-8"?>
<roll_call_vote><congress>119</congress><session>2</session><congress_year>2026</congress_year>
<vote_number>{roll:05d}</vote_number><vote_date>{date}, 03:45 PM</vote_date>
<modify_date>December 1, 2026, 09:00 AM</modify_date><question>{question}</question>
<vote_title>{title}</vote_title><majority_requirement>1/2</majority_requirement><vote_result>Agreed to</vote_result>
<document><document_name>{document}</document_name></document>
<amendment><amendment_number>{number}</amendment_number><amendment_purpose>{purpose}</amendment_purpose></amendment>
<count><yeas>{yea}</yeas><nays>{nay}</nays><present>0</present><absent>0</absent></count><members></members></roll_call_vote>
"""
MONTHS = {"Jan": "January", "Feb": "February", "Mar": "March"}


def house(raw, roll, document, yea, nay, date="7-Jan-2026", congress=119, session="2nd", question="On Passage"):
    folder = raw / "2026" / "house_votes" / ("2026" if congress == 119 else "2021")
    folder.mkdir(parents=True, exist_ok=True)
    text = HOUSE.format(
        roll=roll, document=document, yea=yea, nay=nay, date=date, congress=congress, session=session, question=question
    )
    (folder / f"roll{roll}.xml").write_text(text)


def senate(
    raw, roll, document, yea, nay, date="January 9, 2026", question="On Passage of the Bill", title="A bill",
    number="", purpose="",
):
    text = SENATE.format(
        roll=roll, document=document, yea=yea, nay=nay, date=date, question=question, title=title, number=number,
        purpose=purpose,
    )
    (raw / "2026" / "senate_votes" / "119_2" / f"vote_119_2_{roll:05d}.xml").write_text(text)


def bill(raw, kind, number, congress=119):
    """A Bill Status record shaped like the fixture's, under a title of its own so no short title matches by accident."""
    source = (raw / "2026/govinfo_bills/119/s/BILLSTATUS-119s9999.xml").read_text()
    text = source.replace("<type>S</type>", f"<type>{kind.upper()}</type>").replace("<number>9999</number>", f"<number>{number}</number>")
    text = text.replace("<congress>119</congress>", f"<congress>{congress}</congress>")
    text = text.replace("Placeholder Act of 2026", f"Swipe Test {kind} {number}")
    folder = raw / "2026" / "govinfo_bills" / str(congress) / kind
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"BILLSTATUS-{congress}{kind}{number}.xml").write_text(text)


def lobbying(raw, year, descriptions):
    filings = [
        {
            "filing_uuid": f"30000000-0000-0000-0000-{year}{n:08d}",
            "filing_type": "Q1",
            "filing_year": year,
            "filing_period": "first_quarter",
            "dt_posted": f"{year}-04-11T10:00:00-04:00",
            "income": None,
            "expenses": "1000.00",
            "filing_document_url": f"https://lda.gov/filings/public/filing/{n}/print/",
            "registrant": {"id": 500 + n, "name": "PLACEHOLDER LOBBY"},
            "client": {"id": 600 + n, "name": "PLACEHOLDER CORPORATION"},
            "lobbying_activities": [{"general_issue_code": "TAX", "description": text}],
        }
        for n, text in enumerate(descriptions, start=1)
    ]
    folder = raw / "2026" / "lda_filings" / f"{year}_first_quarter"
    folder.mkdir(parents=True, exist_ok=True)
    page = {"count": len(filings), "next": None, "previous": None, "results": filings}
    (folder / "page-0001.json").write_text(json.dumps(page))


@pytest.fixture(scope="module")
def cards(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("swipe")
    raw = copy_fixtures(tmp_path)
    for number in (101, 102, 103, 104, 108, 109, 110, 111):
        bill(raw, "hr", number)
    bill(raw, "s", 106)
    bill(raw, "hr", 107, congress=117)
    lobbying(raw, 2025, [f"H.R. {n}" for n in (101, 102, 103, 108, 109, 110, 111)] + ["S. 106"])
    lobbying(raw, 2021, ["H.R. 107"])
    # 101: House only, a one-vote margin. 103: House only, a ten-vote margin.
    house(raw, 101, "H R 101", 216, 215)
    house(raw, 103, "H R 103", 220, 210)
    # 102: both chambers; the House margin is wide, the Senate's is 2 points, so the bill's margin is 2 points.
    house(raw, 102, "H R 102", 300, 100)
    senate(raw, 102, "H.R. 102", 51, 49)
    # 104: the closest House vote of all, but no funder lobbied on it.
    house(raw, 104, "H R 104", 218, 217)
    # 107: lobbied, but voted in the 117th Congress, two Congresses back.
    house(raw, 107, "H R 107", 218, 217, date="7-Feb-2021", congress=117, session="1st")
    # 108, 109: the same margin on the same day; the bill key breaks the tie. 110: the same margin a day later.
    house(raw, 108, "H R 108", 230, 200, date="9-Mar-2026")
    house(raw, 109, "H R 109", 230, 200, date="9-Mar-2026")
    house(raw, 110, "H R 110", 230, 200, date="10-Mar-2026")
    # 111: a House vote on passage, then the Senate concurring with a narrower House vote after: the newest counts.
    house(raw, 111, "H R 111", 400, 20, date="1-Feb-2026")
    house(raw, 112, "H R 111", 330, 100, date="1-Mar-2026", question="On Motion to Concur in the Senate Amendment")
    # 106: a Senate amendment vote, its own card, on a bill with a funder.
    senate(
        raw, 106, "S. 106", 52, 48, question="On the Amendment", title="Test Amdt. No. 1", number="S.Amdt. 1",
        purpose="To test the swipe",
    )
    # 113: a second, wider amendment vote on the same bill; the bill keeps only its closest one.
    senate(
        raw, 113, "S. 106", 60, 40, question="On the Amendment", title="Test Amdt. No. 2", number="S.Amdt. 2",
        purpose="To test the cap",
    )
    work = tmp_path / "work"
    assert install_packages(raw, work, DBT_PROJECT).returncode == 0
    # These rolls print totals but list no members, so the two checks that members add up to the totals are skipped.
    result = run_dbt(
        raw, work, "build", "--exclude", "assert_house_positions_match_totals", "assert_senate_positions_match_totals"
    )
    assert result.returncode == 0, result.stdout
    return work


def ranked(work) -> list[tuple]:
    sql = "select rank, card_key, chambers, margin_pct from swipe_bills where bill_key <> '119-hr-9999' order by rank"
    return query(work, sql)


def test_cards_rank_both_chambers_first_then_closest_margin_then_later_vote_then_bill_key(cards):
    assert ranked(cards) == [
        (1, "119-hr-102", "both", 2.0),
        (2, "119-hr-101", "house", 0.2),
        (3, "119-hr-103", "house", 2.3),
        (4, "119-s-106/amdt/S-119-2-106", "senate", 4.0),
        (5, "119-hr-110", "house", 7.0),
        (6, "119-hr-108", "house", 7.0),
        (7, "119-hr-109", "house", 7.0),
        (8, "119-hr-111", "house", 53.5),
    ]


def test_a_bill_no_funder_lobbied_on_and_a_vote_two_congresses_back_are_out(cards):
    keys = {row[1] for row in ranked(cards)}
    assert "119-hr-104" not in keys
    assert "117-hr-107" not in keys


def test_a_chambers_margin_is_its_newest_counted_final_vote(cards):
    [row] = query(cards, "select margin_pct, reason from swipe_bills where card_key = '119-hr-111'")
    assert row == (53.5, "House voted 330 to 100; 1 funder lobbied on it")


def test_the_reason_gives_each_chambers_vote_and_the_funder_count_in_plain_words(cards):
    [row] = query(cards, "select reason from swipe_bills where card_key = '119-hr-102'")
    assert row == ("House voted 300 to 100 and Senate voted 51 to 49; 1 funder lobbied on it",)


def test_an_amendment_vote_is_its_own_card_that_says_so(cards):
    [row] = query(cards, "select card_kind, reason from swipe_bills where bill_key = '119-s-106'")
    assert row == ("amendment", "Senate voted 52 to 48, on an amendment to this bill; 1 funder lobbied on it")


def test_ranks_run_from_one_with_no_gaps(cards):
    ranks = [row[0] for row in query(cards, "select rank from swipe_bills order by rank")]
    assert ranks == list(range(1, len(ranks) + 1))
    assert len(ranks) == 8


def verdict(work) -> dict:
    [(body,)] = query(work, "select body from verdict_screen")
    return json.loads(body)


def test_verdict_json_lists_the_cards_in_rank_order_with_their_bills_and_votes(cards):
    screen = verdict(cards)
    assert screen["schema"] == "verdict/1"
    assert [card["rank"] for card in screen["cards"]] == list(range(1, 9))
    first = screen["cards"][0]
    assert (first["card_key"], first["chambers"], first["margin_pct"]) == ("119-hr-102", "both", 2.0)
    assert first["title"].startswith("Swipe Test hr 102")
    assert first["rolls"] == [
        {"roll": "119-2-H-102", "chamber": "H", "kind": "passage", "yea": 300, "nay": 100},
        {"roll": "119-2-S-102", "chamber": "S", "kind": "passage", "yea": 51, "nay": 49},
    ]
    assert first["reason"].startswith("House voted 300 to 100 and Senate voted 51 to 49")


def test_a_card_lists_the_funders_who_lobbied_with_a_link_to_each_filing(cards):
    first = verdict(cards)["cards"][0]
    [funder] = first["funders"]
    assert funder["client_name"] == "PLACEHOLDER CORPORATION"
    assert funder["filing_count"] == len(funder["filings"]) == 1
    assert funder["filings"][0].startswith("https://lda.gov/filings/public/filing/")


def test_an_amendment_card_carries_the_amendments_purpose_and_a_bill_card_does_not(cards):
    by_key = {card["card_key"]: card for card in verdict(cards)["cards"]}
    assert by_key["119-s-106/amdt/S-119-2-106"]["amendment_purpose"] == "To test the swipe"
    assert by_key["119-hr-102"]["amendment_purpose"] is None


def test_verdict_json_says_when_the_lobbying_was_fetched_only_when_it_is_known(cards):
    assert verdict(cards)["lobbying_retrieved_on"] is None


def test_a_bill_keeps_only_its_closest_amendment_vote(cards):
    rows = query(cards, "select card_key from swipe_bills where bill_key = '119-s-106' order by rank")
    assert rows == [("119-s-106/amdt/S-119-2-106",)]
