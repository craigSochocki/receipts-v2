"""Step 9's data: how each money group voted on each swipe card, in verdict.json. The member-votes test's roster seats
P000001 (AIPAC and corporate PAC money, so group aipac); the senators have no money on file (group none); the House's
other voter, P000009, is on no seat and is not counted."""

import json

import pytest
from dbt_runner import build, copy_fixtures, query
from test_dbt_member_votes import ROSTER

from model.screens import MemberVotesScreen
from publish.check import check_screen

pytestmark = pytest.mark.dbt


def filing(n: int, description: str) -> dict:
    uuid = f"40000000-0000-0000-0000-{n:012d}"
    return {
        "filing_uuid": uuid, "filing_type": "Q1", "filing_year": 2025, "filing_period": "first_quarter",
        "dt_posted": "2025-04-11T10:00:00-04:00", "income": None, "expenses": "1000.00",
        "filing_document_url": f"https://lda.gov/filings/public/filing/{uuid}/print/",
        "registrant": {"id": 700 + n, "name": "PLACEHOLDER LOBBY"}, "client": {"id": 800 + n, "name": "PLACEHOLDER CORPORATION"},
        "lobbying_activities": [{"general_issue_code": "TAX", "description": description}],
    }


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    work = tmp_path_factory.mktemp("blocs")
    raw = copy_fixtures(work)
    # P000004 leads the Senate and votes no on a cloture vote that fails.
    leads = {"title": "Senate Majority Leader", "chamber": "senate", "start": "2025-01-03"}
    roster = [{**one, "leadership_roles": [leads]} if one["id"]["bioguide"] == "P000004" else one for one in ROSTER]
    (raw / "2026" / "legislators" / "legislators-current.json").write_text(json.dumps(roster))
    twin = (raw / "2026/govinfo_bills/119/s/BILLSTATUS-119s9999.xml").read_text()
    twin = twin.replace("<type>S</type>", "<type>HR</type>").replace("Placeholder Act of 2026", "House Twin Act of 2026")
    (raw / "2026/govinfo_bills/119/hr").mkdir()
    (raw / "2026/govinfo_bills/119/hr/BILLSTATUS-119hr9999.xml").write_text(twin)
    # The Senate's cloture vote on S. 9999 comes the day after it passed, so it stands beside the final vote.
    gate = (raw / "2026/senate_votes/119_2/vote_119_2_00001.xml").read_text()
    for old, new in (
        ("<vote_number>00001<", "<vote_number>00340<"), ("January 8, 2026", "January 9, 2026"),
        ("<question>On Passage of the Bill<", "<question>On the Cloture Motion<"),
        ("<vote_title>Placeholder Act of 2026<", "<vote_title>Motion to Invoke Cloture on S. 9999<"),
        ("<vote_result>Bill Passed<", "<vote_result>Cloture Motion Agreed to<"),
    ):
        assert old in gate
        gate = gate.replace(old, new)
    (raw / "2026/senate_votes/119_2/vote_119_2_00340.xml").write_text(gate)
    failed = gate.replace("<vote_number>00340<", "<vote_number>00341<").replace("Cloture Motion Agreed to", "Cloture Motion Rejected")
    (raw / "2026/senate_votes/119_2/vote_119_2_00341.xml").write_text(failed)
    # The day before S. 9999 passed, the Senate killed an amendment to it.
    killed = gate
    for old, new in (
        ("<vote_number>00340<", "<vote_number>00342<"), ("January 9, 2026", "January 7, 2026"),
        ("<question>On the Cloture Motion<", "<question>On the Motion to Table<"),
        ("<vote_title>Motion to Invoke Cloture on S. 9999<", "<vote_title>Motion to Table Placeholder Amdt. No. 5<"),
        ("<vote_result>Cloture Motion Agreed to<", "<vote_result>Motion to Table Agreed to<"),
    ):
        assert old in killed
        killed = killed.replace(old, new)
    (raw / "2026/senate_votes/119_2/vote_119_2_00342.xml").write_text(killed)
    page = {"count": 2, "next": None, "previous": None, "results": [filing(1, "S. 9999"), filing(2, "H.R. 9999")]}
    (raw / "2026/lda_filings/2025_first_quarter/page-0002.json").write_text(json.dumps(page))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2026-12-07")
        result = build(raw, work)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


@pytest.fixture(scope="module")
def cards(world):
    [(body,)] = query(world, "select body from verdict_screen")
    return {card["card_key"]: card for card in json.loads(body)["cards"]}


def blocs(card: dict) -> list[tuple]:
    return [(bloc["group"], bloc["yes"], bloc["no"], bloc["other"]) for bloc in card["blocs"]]


def test_a_card_lists_all_four_groups_in_the_funding_storys_order_zeros_included(cards):
    assert [bloc["group"] for bloc in cards["119-hr-9999"]["blocs"]] == ["aipac", "corporate", "other", "none"]


def test_a_member_who_took_aipac_money_votes_in_the_aipac_group_and_an_unseated_voter_is_left_out(cards):
    assert blocs(cards["119-hr-9999"]) == [("aipac", 0, 1, 0), ("corporate", 0, 0, 0), ("other", 0, 0, 0), ("none", 0, 0, 0)]


def test_senators_with_no_money_on_file_vote_in_the_none_group_on_the_cards_counted_vote(cards):
    card = cards["119-s-9999"]
    assert [roll["roll"] for roll in card["rolls"]] == ["119-2-S-1"]
    assert blocs(card) == [("aipac", 0, 0, 0), ("corporate", 0, 0, 0), ("other", 0, 0, 0), ("none", 2, 1, 0)]


def member_file(world, candidate_id: str) -> dict:
    [(body,)] = query(world, f"select body from member_votes_screens where path = 'member-votes/{candidate_id}.json'")
    check_screen(MemberVotesScreen, "member-votes", body)
    return json.loads(body)


def test_a_senators_file_has_the_procedural_votes_that_count_on_the_cards_bills(world):
    [_leader_no, vote, _killed] = member_file(world, "S0YY00033")["procedural"]
    assert (vote["roll"], vote["bill_key"]) == ("119-2-S-340", "119-s-9999")
    assert (vote["kind"], vote["side"], vote["weight"]) == ("cloture_passage", "against", 0.5)
    assert (vote["question"], vote["result"]) == ("On the Cloture Motion", "Cloture Motion Agreed to")


def test_the_majority_leaders_no_on_failed_cloture_is_listed_and_not_scored(world):
    [vote, _carried, _killed] = member_file(world, "S0YY00033")["procedural"]
    assert (vote["roll"], vote["side"], vote["weight"], vote["leader_no"]) == ("119-2-S-341", "against", 0, True)
    [other, _killed] = member_file(world, "S0XX00011")["procedural"]
    assert (other["roll"], other["weight"], other["leader_no"]) == ("119-2-S-341", 0.5, False)


def test_a_vote_to_kill_an_amendment_is_listed_and_not_scored_even_before_a_final_vote(world):
    vote = member_file(world, "S0YY00033")["procedural"][-1]
    assert (vote["roll"], vote["bill_key"], vote["kind"]) == ("119-2-S-342", "119-s-9999", "table_amendment")
    assert (vote["side"], vote["weight"], vote["leader_no"]) == ("none", 0, False)
    assert (vote["position"], vote["title"]) == ("no", "Motion to Table Placeholder Amdt. No. 5")


def test_a_members_file_has_their_funding_score_and_the_figures_it_follows_from(world):
    money = member_file(world, "H6XX01001")["funding"]
    kept = money["corporate_pac_cents"] + money["aipac_cents"] + money["udp_for_cents"]
    assert kept > 0 and money["total_raised_cents"] > 0
    assert money["score"] == pytest.approx(100 * (1 - min(1, kept / money["total_raised_cents"])), abs=0.051)


def test_a_member_with_no_money_on_file_has_no_funding_score(world):
    assert member_file(world, "S0XX00011")["funding"] is None


def test_a_card_whose_policy_area_no_dial_covers_has_no_issue(cards):
    assert cards["119-s-9999"]["issue"] is None
