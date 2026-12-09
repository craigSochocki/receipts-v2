"""Step 9's data: how each money group voted on each swipe card, in verdict.json. The member-votes test's roster seats
P000001 (AIPAC and corporate PAC money, so group aipac); the senators have no money on file (group none); the House's
other voter, P000009, is on no seat and is not counted."""

import json

import pytest
from dbt_runner import build, copy_fixtures, query
from test_dbt_member_votes import ROSTER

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
def cards(tmp_path_factory):
    work = tmp_path_factory.mktemp("blocs")
    raw = copy_fixtures(work)
    (raw / "2026" / "legislators" / "legislators-current.json").write_text(json.dumps(ROSTER))
    twin = (raw / "2026/govinfo_bills/119/s/BILLSTATUS-119s9999.xml").read_text()
    twin = twin.replace("<type>S</type>", "<type>HR</type>").replace("Placeholder Act of 2026", "House Twin Act of 2026")
    (raw / "2026/govinfo_bills/119/hr").mkdir()
    (raw / "2026/govinfo_bills/119/hr/BILLSTATUS-119hr9999.xml").write_text(twin)
    page = {"count": 2, "next": None, "previous": None, "results": [filing(1, "S. 9999"), filing(2, "H.R. 9999")]}
    (raw / "2026/lda_filings/2025_first_quarter/page-0002.json").write_text(json.dumps(page))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2026-12-07")
        result = build(raw, work)
    assert result.returncode == 0, result.stdout[-3000:]
    [(body,)] = query(work, "select body from verdict_screen")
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
