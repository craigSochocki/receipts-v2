"""The profile screen files (docs/superpowers/specs/2026-12-15-member-profile-design.md, slice 1): each seated
member's funders, biggest first, with the member's votes on the bills each funder lobbied on, beside the challenger.
The world seats the fixture votes' House member in MI-01, has the fixture PAC's sponsor lobby on H.R. 9999, and
files a challenger for MI-01 in 2028. Fixture amounts are whole dollars."""

import csv
import json
import re
from pathlib import Path

import pytest
from dbt_runner import build, copy_fixtures, copy_project, copy_rules, query
from test_dbt_lobbying_funders import QUARTER, filing
from test_dbt_member_votes import ROSTER

pytestmark = pytest.mark.dbt

READS = ("+profile_screens",)

# Written summary sentences: one whose claim matches tonight's facts, one whose figure has moved since it was
# written, and one with no claim at all.
SUMMARIES = [
    {"candidate_id": "H6XX01001", "sentence_no": 1, "text": "[2 committees](funder_count) gave to Placeholder.",
     "written_on": "2026-12-15"},
    {"candidate_id": "H6XX01001", "sentence_no": 2, "text": "Placeholder has [raised $999.9 million](raised).",
     "written_on": "2026-12-15"},
    {"candidate_id": "H6XX01001", "sentence_no": 3, "text": "Placeholder serves in the House.", "written_on": "2026-12-15"},
]

CHALLENGER = "H8XX01009|PLACEHOLDER, FRANKIE|REP|2028|MI|H|01|C|C|C90000009|||PLACEHOLDER CITY|MI|48220\n"

# Donors' gifts earmarked through the union PAC and through ActBlue, as the member's committee filed them.
EARMARKS_2026 = (
    "C90000001|N|Q1|P2026|202604159000000901|15E|IND|PLACEHOLDER, RILEY|PLACEHOLDER CITY|MI|48220|PLACEHOLDER EMPLOYER|"
    "PLACEHOLDER OCCUPATION|03252026|300|C90000102|SA11AI.9|9000001||EARMARKED THROUGH UNION PAC|4000000000000000901\n"
    "C90000001|N|Q1|P2026|202604159000000902|15E|IND|PLACEHOLDER, QUINN|PLACEHOLDER CITY|MI|48220|PLACEHOLDER EMPLOYER|"
    "PLACEHOLDER OCCUPATION|03262026|40|C00401224|SA11AI.9|9000001||EARMARKED THROUGH ACTBLUE|4000000000000000902\n"
)
# AIPAC's own filing of the 2024 earmark it passed on, which the member's committee also filed as a 15E.
AIPAC_FILES_ITS_EARMARK_2024 = (
    "C00797670|N|Q3|P2024|202410159000002404|24K|CCM|PLACEHOLDER ALEX FOR CONGRESS|PLACEHOLDER CITY|MI|48220|||"
    "09152024|2500|C90000001|H6XX01001|SB23.9|9002404||EARMARKED CONTRIBUTION|4100000000000002404\n"
)

# A senator whose only funder is a conduit: two donors' gifts it passed on (15E naming it) and one lump check it
# filed without naming the donors (24K, no memo), as Democracy Engine files them.
CONDUIT = "C00468314"
CONDUIT_SENATOR = {
    "cn": "S0XX00011|PLACEHOLDER, MORGAN|DEM|2030|MI|S|00|I|C|C90000010|||PLACEHOLDER CITY|MI|48220\n",
    "ccl": "S0XX00011|2030|2026|C90000010|S|P|11\n",
    "cm": (
        "C90000010|PLACEHOLDER MORGAN FOR SENATE|PLACEHOLDER, TREASURER|||PLACEHOLDER CITY|MI|48220|P|S|DEM|Q|||S0XX00011\n"
        f"{CONDUIT}|DEMOCRACY ENGINE, INC., PAC|PLACEHOLDER, TREASURER|||PLACEHOLDER CITY|DC|20001|U|Q||M|C||\n"
    ),
    "indiv": (
        "C90000010|N|Q2|P2030|202607159000000911|15E|IND|PLACEHOLDER, SAM|PLACEHOLDER CITY|MI|48220|PLACEHOLDER EMPLOYER|"
        f"PLACEHOLDER OCCUPATION|04012026|500|{CONDUIT}|SA11AI.9|9000911||EARMARKED THROUGH CONDUIT|4000000000000000911\n"
        "C90000010|N|Q2|P2030|202607159000000912|15E|IND|PLACEHOLDER, TAYLOR|PLACEHOLDER CITY|MI|48220|PLACEHOLDER EMPLOYER|"
        f"PLACEHOLDER OCCUPATION|04022026|700|{CONDUIT}|SA11AI.9|9000912||EARMARKED THROUGH CONDUIT|4000000000000000912\n"
    ),
    "pas2": (
        f"{CONDUIT}|N|M6|P2030|202606189000000913|24K|CCM|PLACEHOLDER MORGAN FOR SENATE|PLACEHOLDER CITY|MI|48220|||"
        "05212026|1000|C90000010|S0XX00011|SB23.9|9000913|||4100000000000000913\n"
    ),
}
CONDUIT_FILES = {"cn": "cn.txt", "ccl": "ccl.txt", "cm": "cm.txt", "indiv": "itcont.txt", "pas2": "itpas2.txt"}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    work = tmp_path_factory.mktemp("profiles")
    raw = copy_fixtures(work)
    (raw / "2026" / "legislators" / "legislators-current.json").write_text(json.dumps(ROSTER))
    page = {"count": 1, "next": None, "previous": None, "results": [filing(1, "PLACEHOLDER CORPORATION", "H.R. 9999")]}
    (raw / QUARTER / "page-0002.json").write_text(json.dumps(page))
    bills = raw / "2026" / "govinfo_bills" / "119"
    (bills / "hr").mkdir()
    house_bill = (bills / "s" / "BILLSTATUS-119s9999.xml").read_text().replace("<type>S</type>", "<type>HR</type>")
    (bills / "hr" / "BILLSTATUS-119hr9999.xml").write_text(house_bill)
    with (raw / "2026" / "cn" / "cn.txt").open("a") as candidates:
        candidates.write(CHALLENGER)
    with (raw / "2026" / "indiv" / "itcont.txt").open("a") as gifts:
        gifts.write(EARMARKS_2026)
    with (raw / "2024" / "pas2" / "itpas2.txt").open("a") as gifts:
        gifts.write(AIPAC_FILES_ITS_EARMARK_2024)
    for key, file_name in CONDUIT_FILES.items():
        with (raw / "2026" / key / file_name).open("a") as rows:
            rows.write(CONDUIT_SENATOR[key])
    rules = copy_rules(work)
    with (rules / "seeds" / "profile_summaries.csv").open("w", newline="") as seed:
        writer = csv.DictWriter(seed, fieldnames=list(SUMMARIES[0]))
        writer.writeheader()
        writer.writerows(SUMMARIES)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", "2026-12-07")
        result = build(raw, work, project=copy_project(work, rules), select=READS)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


def profile(world, candidate_id: str) -> dict:
    [(body,)] = query(world, f"select body from profile_screens where path = 'profiles/{candidate_id}.json'")
    return json.loads(body)


def funder(file: dict, committee_id: str) -> dict:
    [row] = [line for line in file["funders"] if line["committee_id"] == committee_id]
    return row


def test_funders_are_committees_biggest_first_with_each_filed_gift(world):
    file = profile(world, "H6XX01001")
    assert [line["committee_id"] for line in file["funders"]] == ["C00797670", "C90000101", "C90000102"]
    pac = funder(file, "C90000101")
    assert (pac["amount_cents"], pac["gift_count"]) == (100000, 1)
    assert pac["gifts"] == [
        {
            "source_id": "4100000000000000002",
            "contribution_date": "2026-03-21",
            "amount_cents": 100000,
            "image_number": "202604159000000102",
            "earmarked": False,
        }
    ]


def test_gifts_donors_earmarked_through_a_committee_count_as_that_committees(world):
    union = funder(profile(world, "H6XX01001"), "C90000102")
    assert (union["name"], union["amount_cents"], union["gift_count"]) == ("PLACEHOLDER UNION PAC", 30000, 1)
    [gift] = union["gifts"]
    assert (gift["source_id"], gift["earmarked"]) == ("4000000000000000901", True)


def test_actblue_and_winred_only_process_payments_so_are_never_funders(world):
    file = profile(world, "H6XX01001")
    listed = [line["committee_id"] for line in file["funders"] + file["all_cycles"]["funders"]]
    assert "C00401224" not in listed and "C00694323" not in listed


def test_an_earmark_the_committee_also_filed_counts_once_across_every_race(world):
    [aipac] = [line for line in profile(world, "H6XX01001")["all_cycles"]["funders"] if line["committee_id"] == "C00797670"]
    assert aipac["amount_cents"] == 500000 + 250000
    assert {(gift["source_id"], gift["earmarked"]) for gift in aipac["gifts"]} == {
        ("4100000000000000001", False), ("4100000000000002402", True),
    }


def test_a_funders_row_holds_the_members_votes_on_the_bill_it_lobbied_on_with_the_filing(world):
    pac = funder(profile(world, "H6XX01001"), "C90000101")
    assert pac["lobbied_bill_count"] == 1
    [bill] = pac["bills"]
    assert bill["bill_key"] == "119-hr-9999"
    assert bill["filings"] == ["https://lda.gov/filings/public/filing/20000000-0000-0000-0000-000000000001/print/"]
    [vote] = bill["votes"]
    assert (vote["roll"], vote["position"]) == ("119-2-H-2", "no")
    assert vote["source_url"] == "https://clerk.house.gov/evs/2026/roll002.xml"


def test_amendment_votes_are_left_out_of_a_funders_bill(world):
    [bill] = funder(profile(world, "H6XX01001"), "C90000101")["bills"]
    assert "119-2-H-3" not in [vote["roll"] for vote in bill["votes"]]


def test_a_funder_that_lobbied_on_nothing_has_no_bills(world):
    other = funder(profile(world, "H6XX01001"), "C00797670")
    assert (other["lobbied_bill_count"], other["bills"]) == (0, [])


def test_a_conduit_funder_splits_its_money_by_donor_bloc_and_keeps_the_lump_apart(world):
    conduit = funder(profile(world, "S0XX00011"), CONDUIT)
    assert conduit["amount_cents"] == 220000
    assert conduit["donor_count"] == 2
    # Taylor also gave to a PAC too small to sit in a bloc (Other PACs); Sam gave to none (No PACs); the lump check
    # names no one.
    assert conduit["donor_blocs"] == [
        {"name": "Donors not named in filings", "amount_cents": 100000, "donors": 0},
        {"name": "Other PACs", "amount_cents": 70000, "donors": 1},
        {"name": "No PACs", "amount_cents": 50000, "donors": 1},
    ]
    assert all(gift["earmarked"] for gift in conduit["gifts"])


def test_an_ordinary_committee_has_no_bloc_split(world):
    pac = funder(profile(world, "H6XX01001"), "C90000101")
    assert (pac["donor_count"], pac["donor_blocs"]) == (None, [])


def test_the_challenger_is_who_filed_for_the_seats_next_election(world):
    file = profile(world, "H6XX01001")
    assert file["challenger"]["candidate_id"] == "H8XX01009"
    assert file["other_challengers"] == 0
    assert funder(file, "C90000101")["challenger_amount_cents"] is None


def test_a_senator_shows_alone_when_no_one_filed_for_their_seats_next_election(world):
    file = profile(world, "S0XX00022")  # class 2: 2026 has passed, so the next is 2032
    assert (file["challenger"], file["other_challengers"]) == (None, 0)


def test_a_senators_challenger_filed_for_the_year_their_class_is_next_up(world):
    assert profile(world, "S0XX00011")["challenger"]["candidate_id"] == "S4MI00002"  # class 1: 2030


def test_a_member_no_committee_gave_to_has_no_funders(world):
    assert profile(world, "S0XX00022")["funders"] == []


def facts(world, candidate_id: str) -> dict:
    rows = query(world, f"select fact_id, shown from profile_facts where candidate_id = '{candidate_id}'")
    return dict(rows)


def test_facts_count_the_committees_that_gave_and_those_whose_sponsor_lobbied(world):
    member = facts(world, "H6XX01001")
    assert (member["funder_count"], member["lobbying_funders"]) == ("2", "1")
    assert re.fullmatch(r"\$[\d,]+(\.\d million)?", member["raised"])


def test_a_summary_keeps_only_sentences_whose_every_claim_still_matches_the_facts(world):
    summary = profile(world, "H6XX01001")["summary"]
    assert summary["basis"] == "two AI reads agreed"
    [sentence] = summary["sentences"]
    assert sentence["text"] == "[2 committees](funder_count) gave to Placeholder."
    [claim] = sentence["claims"]
    assert (claim["fact_id"], claim["text"], claim["link"]) == ("funder_count", "2 committees", "#pf-funders")


def test_a_member_with_no_written_summary_has_none(world):
    assert profile(world, "S0XX00022")["summary"] is None


def test_left_right_is_the_newest_voteview_score_in_the_members_own_chamber(world):
    house = profile(world, "H6XX01001")["left_right"]
    assert (house["score"], house["congress"], house["chamber"]) == (-0.35, 119, "House")
    # A House score in the 119th is another chamber's, so the senator keeps their 118th Senate score.
    senate = profile(world, "S0XX00022")["left_right"]
    assert (senate["score"], senate["congress"], senate["chamber"]) == (0.45, 118, "Senate")


def test_left_right_carries_the_members_party_middle_and_spread_in_that_chamber_and_congress(world):
    house = profile(world, "H6XX01001")["left_right"]
    assert house["party"] == "DEM"
    assert house["party_low"] <= house["party_middle"] <= house["party_high"]


def test_a_profile_names_the_members_portrait_and_the_year_they_joined_their_chamber(world):
    member = profile(world, "H6XX01001")
    assert member["bioguide_id"] is not None
    assert isinstance(member["chamber_since"], int)


def test_outside_spending_is_never_null_inside_its_object(world):
    for (body,) in query(world, "select body from profile_screens where path like 'profiles/%'"):
        outside = json.loads(body).get("outside")
        if outside is not None:
            assert all(isinstance(value, int) and value >= 0 for value in outside.values())


def test_a_member_voteview_has_not_scored_has_no_left_right(world):
    assert profile(world, "S0XX00011")["left_right"] is None


def test_the_pro_israel_box_shows_aipac_beside_the_clean_rules_figure(world):
    [(years, kept)] = query(
        world,
        "select years, aipac_kept_cents from clean_marks where candidate_id = 'H6XX01001' and mark_kind = 'current' "
        "and mark <> 'no_money' order by congress desc limit 1",
    )
    box = profile(world, "H6XX01001")["pro_israel"]
    assert box["years"] == years
    [aipac] = [pac for pac in box["pacs"] if pac["key"] == "aipac_pac"]
    assert (aipac["name"], aipac["kept_cents"], aipac["source_url"]) == ("AIPAC PAC", kept, "https://aipac.org/politics")


def test_every_listed_pac_row_has_money_except_aipac(world):
    for (body,) in query(world, "select body from profile_screens where path like 'profiles/%'"):
        box = json.loads(body).get("pro_israel")
        if box is None:
            continue
        assert any(pac["key"] == "aipac_pac" for pac in box["pacs"])
        assert all(pac["kept_cents"] + pac["helped_cents"] + pac["against_cents"] > 0
                   for pac in box["pacs"] if pac["key"] != "aipac_pac")


def test_all_cycles_has_a_bar_per_race_with_each_campaigns_own_report(world):
    """Closed cycles come from weball, this cycle from webl; contributions = people + committees + parties, and the
    candidate's own money sits beside them, outside the total."""
    all_cycles = profile(world, "H6XX01001")["all_cycles"]
    races = {race["cycle"]: race for race in all_cycles["races"]}
    assert sorted(races) == [2024, 2026]
    [campaign_2024] = races[2024]["campaigns"]
    assert campaign_2024 | {"coverage_end_date": None} == {
        "fec_id": "H6XX01001", "office": "House", "contributions_cents": 900000, "individual_cents": 600000,
        "committee_cents": 250000, "party_cents": 50000, "own_cents": 30000, "total_receipts_cents": 900000,
        "coverage_end_date": None,
    }
    assert campaign_2024["coverage_end_date"] == "2024-12-31"
    assert [campaign["own_cents"] for campaign in races[2026]["campaigns"]] == [0]
    assert (all_cycles["first_cycle"], all_cycles["last_cycle"]) == (2024, 2026)
    assert all_cycles["contributions_cents"] == sum(race["contributions_cents"] for race in all_cycles["races"])


def test_all_cycles_funders_are_every_committee_that_gave_biggest_first(world):
    funders = profile(world, "H6XX01001")["all_cycles"]["funders"]
    amounts = [funder["amount_cents"] for funder in funders]
    assert amounts == sorted(amounts, reverse=True) and amounts
    assert all(gift["cycle"] in (2024, 2026) for funder in funders for gift in funder["gifts"])


def test_written_ranks_read_as_a_percent_never_n_in_100():
    seed = Path(__file__).resolve().parents[2] / "rules" / "seeds" / "profile_summaries.csv"
    assert " in 100" not in seed.read_text()
