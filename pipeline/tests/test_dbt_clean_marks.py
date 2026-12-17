"""Craig's clean rule: two marks per member per Congress, Clean (current term) and Career Clean (all FEC history).

The test world (placeholder members, real states) gives each member one kind of money: a corporate PAC's single
dollar, a corporate PAC check sent back in full or in part, an AIPAC earmark, a state party's ads, a super PAC's
ads against an opponent, nothing at all, and AIPAC checks to two class 3 senators in 2019 and 2023.
"""

import json

import pytest
from dbt_runner import build, copy_fixtures, drop_votes, query

pytestmark = pytest.mark.dbt

AS_OF = "2026-12-07"
AIPAC = "C00797670"
CORPORATE_PAC = "C90000101"
SECOND_CORPORATE_PAC = "C90000109"
SUPER_PAC = "C90000201"
STATE_PARTY = "C90000301"


def member(bioguide: str, name: str, fec: str | list[str], term: dict) -> dict:
    ids = fec if isinstance(fec, list) else [fec]
    return {"id": {"bioguide": bioguide, "fec": ids}, "name": {"official_full": name}, "terms": [term]}


def rep(district: int) -> dict:
    return {"type": "rep", "state": "MI", "district": district, "start": "2025-01-03", "end": "2027-01-03",
            "party": "Democrat"}


def sen(state: str) -> dict:
    return {"type": "sen", "state": state, "class": 3, "start": "2023-01-03", "end": "2029-01-03",
            "party": "Democrat"}


ROSTER = [
    member("T100001", "One Dollar", "H6MI04101", rep(4)),
    member("T100002", "Full Refund", "H6MI05102", rep(5)),
    member("T100003", "Partial Refund", "H6XX03003", rep(3)),
    member("T100004", "Earmark Only", "H6MI06104", rep(6)),
    member("T100005", "Party Backed", "H6MI07105", rep(7)),
    member("T100006", "Third Place", "H6MI08308", rep(8)),
    member("T100007", "Alex Placeholder", "H6XX01001", rep(1)),
    member("T100009", "No Money", "H6MI09109", rep(9)),
    member("T100010", "Ohio Class Three", "S2OH00110", sen("OH")),
    member("T100011", "Penn Class Three", "S2PA00111", sen("PA")),
    member("T100012", "Two Pacs", "H6MI10110", rep(10)),
    member("T100013", "Old Refund", "H6MI11111", rep(11)),
    member("T100014", "Two Ids", ["H6MI12112", "S6MI00112"], rep(12)),
]

COMMITTEES = {  # committee: (candidate, name)
    "C91000001": ("H6MI04101", "ONE DOLLAR FOR CONGRESS"),
    "C91000002": ("H6MI05102", "FULL REFUND FOR CONGRESS"),
    "C91000004": ("H6MI06104", "EARMARK ONLY FOR CONGRESS"),
    "C91000006": ("H6MI08308", "THIRD PLACE FOR CONGRESS"),
    "C91000011": ("S2PA00111", "PENN CLASS THREE FOR SENATE"),
    "C91000012": ("H6MI10110", "TWO PACS FOR CONGRESS"),
    "C91000014": ("H6MI12112", "TWO IDS FOR CONGRESS"),
}
SECOND_CORPORATE_PAC_ROW = (f"{SECOND_CORPORATE_PAC}|SECOND PLACEHOLDER CORPORATION PAC|PLACEHOLDER, TREASURER|||"
                            "PLACEHOLDER CITY|MI|48220|B|Q||M|C|SECOND PLACEHOLDER CORPORATION|")


def cm_row(committee_id: str, candidate_id: str, name: str) -> str:
    return f"{committee_id}|{name}|PLACEHOLDER, TREASURER|||PLACEHOLDER CITY|MI|48220|P|{candidate_id[0]}|DEM|Q|||{candidate_id}"


def ccl_row(committee_id: str, candidate_id: str, linkage: int) -> str:
    return f"{candidate_id}|2026|2026|{committee_id}|{candidate_id[0]}|P|{linkage}"


def cn_row(candidate_id: str, name: str, party: str = "DEM") -> str:
    office, state, district = candidate_id[0], candidate_id[2:4], candidate_id[4:6] if candidate_id[0] == "H" else "00"
    return f"{candidate_id}|{name}|{party}|2026|{state}|{office}|{district}|C|C||||PLACEHOLDER CITY|{state}|48220"


def pas2_row(donor: str, recipient: str, candidate_id: str, date: str, dollars: int, sub_id: int) -> str:
    return (f"{donor}|N|Q2|P{date[-4:]}|20260715900{sub_id}|24K|PAC|PLACEHOLDER CAMPAIGN|PLACEHOLDER CITY|MI|48220"
            f"|||{date}|{dollars}|{recipient}|{candidate_id}|SB23.{sub_id}|91{sub_id}|||47{sub_id:015d}")


def refund_row(filer: str, refunded: str, date: str, dollars: int, sub_id: int) -> str:
    return (f"{filer}|N|Q3|P2026|20261015900{sub_id}|22Z|PAC|PLACEHOLDER CORPORATION PAC|PLACEHOLDER CITY|DC|20001"
            f"|||{date}|{dollars}|{refunded}|SB20C.{sub_id}|92{sub_id}|||47{sub_id:015d}")


def indiv_row(committee_id: str, kind: str, earmarked_by: str, dollars: int, sub_id: int) -> str:
    return (f"{committee_id}|N|Q3|P2026|20261015900{sub_id}|{kind}|IND|PLACEHOLDER, PAT|PLACEHOLDER CITY|MI|48220"
            f"|PLACEHOLDER EMPLOYER|PLACEHOLDER OCCUPATION|09152026|{dollars}|{earmarked_by}|SA11AI.{sub_id}|93{sub_id}"
            f"|||47{sub_id:015d}")


def ie_row(candidate_id: str, spender: str, stance: str, dollars: int, file_number: int) -> str:
    fields = [candidate_id, "PLACEHOLDER, TARGET", spender, "PLACEHOLDER SPENDER", "G", "MI", "", "H", "",
              str(dollars), "15-OCT-26", str(dollars), stance, "Placeholder ads", "Placeholder vendor",
              str(file_number), "N", "SE.1", f"2026101590{file_number}", "16-OCT-26", "2026", "", "15-OCT-26"]
    return ",".join(f'"{field}"' for field in fields)


def race_row(race_id: str, outcome: str, ballot_name: str, party: str, votes: int) -> str:
    return (f"{race_id},MI,House,Michigan 8th District,final,{outcome},,{ballot_name},{party},{votes},50.00,10000,1,"
            "2026-11-04T03:12:00Z,2026-11-05T17:16:06Z,Placeholder Secretary of State,"
            f"https://example.org/placeholder-results,2026-11-24T22:24:41Z,https://www.callthemap.com/results/offices/"
            f"{race_id.lower()}")


def append(path, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as file:
        file.write("\n".join(rows) + "\n")


@pytest.fixture(scope="module")
def clean_world(tmp_path_factory):
    work = tmp_path_factory.mktemp("clean")
    raw = copy_fixtures(work)
    drop_votes(raw)
    legislators = raw / "2026" / "legislators"
    (legislators / "legislators-current.json").write_text(json.dumps(ROSTER))
    (legislators / "legislators-historical.json").write_text("[]")
    append(raw / "2026" / "cm" / "cm.txt",
           [*(cm_row(c, cand, name) for c, (cand, name) in COMMITTEES.items()), SECOND_CORPORATE_PAC_ROW])
    append(raw / "2026" / "ccl" / "ccl.txt", [
        *(ccl_row(c, cand, 900 + i) for i, (c, (cand, _)) in enumerate(COMMITTEES.items())),
        ccl_row("C91000014", "S6MI00112", 990),
    ])
    append(raw / "2026" / "cn" / "cn.txt", [
        cn_row("H6MI08108", "PLACEHOLDER, WINNIE"),
        cn_row("H6MI08208", "PLACEHOLDER, TARA", "REP"),
        cn_row("H6MI08308", "PLACEHOLDER, THEO", "IND"),
        *(cn_row(cand, f"PLACEHOLDER, {cand}") for cand, _ in COMMITTEES.values() if cand != "H6MI08308"),
        cn_row("H6MI11111", "PLACEHOLDER, OLD REFUND"),
        cn_row("S6MI00112", "PLACEHOLDER, TWO IDS"),
    ])
    append(raw / "2026" / "pas2" / "itpas2.txt", [
        pas2_row(CORPORATE_PAC, "C91000001", "H6MI04101", "05012026", 1, 1),
        pas2_row(CORPORATE_PAC, "C91000002", "H6MI05102", "05022026", 1000, 2),
        pas2_row(CORPORATE_PAC, "C91000012", "H6MI10110", "05032026", 500, 9),
        pas2_row(SECOND_CORPORATE_PAC, "C91000012", "H6MI10110", "05042026", 300, 10),
        pas2_row(SECOND_CORPORATE_PAC, "C91000012", "H6MI10110", "07042026", -300, 11),
        pas2_row(CORPORATE_PAC, "C91000013", "H6MI11111", "05052026", 400, 12),
        pas2_row(AIPAC, "C91000099", "H6MI08208", "05062026", 120, 18),  # to Winnie's strongest opponent
    ])
    append(raw / "2022" / "pas2" / "itpas2.txt", [pas2_row(CORPORATE_PAC, "C91000013", "H6MI11111", "05012022", 400, 13)])
    append(raw / "2024" / "pas2" / "itpas2.txt", [pas2_row(CORPORATE_PAC, "C91000013", "H6MI11111", "02012023", -400, 14)])
    append(raw / "2024" / "pas2" / "itpas2.txt", [pas2_row(AIPAC, "C91000010", "S2OH00110", "05012023", 1000, 3)])
    append(raw / "2020" / "pas2" / "itpas2.txt", [pas2_row(AIPAC, "C91000011", "S2PA00111", "06012019", 2000, 4)])
    append(raw / "2026" / "oth" / "itoth.txt", [
        refund_row("C91000002", CORPORATE_PAC, "06012026", 1000, 5),
        refund_row("C91000012", CORPORATE_PAC, "06032026", 500, 15),
        refund_row("C91000014", AIPAC, "10012026", 100, 16),
    ])
    append(raw / "2026" / "indiv" / "itcont.txt", [
        indiv_row("C91000004", "15E", AIPAC, 250, 6),
        indiv_row("C91000006", "15", "", 100, 7),
        indiv_row("C91000011", "15", "", 50, 8),
        indiv_row("C91000014", "15E", AIPAC, 300, 17),
    ])
    append(raw / "2026" / "ie" / "independent_expenditure_2026.csv", [
        ie_row("H6MI07105", STATE_PARTY, "S", 3000, 3100001),
        ie_row("H6MI02257", SUPER_PAC, "O", 700, 3100002),
        ie_row("H6MI08208", SUPER_PAC, "O", 800, 3100003),
        ie_row("H6XX02002", SUPER_PAC, "O", 600, 3100004),
        ie_row("H6MI08108", SUPER_PAC, "O", 200, 3100005),  # against Winnie
        ie_row("H6MI08208", SUPER_PAC, "S", 150, 3100006),  # for Winnie's strongest opponent
        ie_row("H6MI08108", AIPAC, "O", 50, 3100007),
        ie_row("H6MI08308", STATE_PARTY, "S", 90, 3100008),  # for a weaker opponent: not against Winnie
    ])
    append(raw / "2026" / "callthemap" / "races.csv", [
        race_row("MI-08", "won", "Winnie Placeholder", "D", 5000),
        race_row("MI-08", "", "Tara Placeholder", "R", 4000),
        race_row("MI-08", "", "Theo Placeholder", "I", 1000),
    ])
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, work)
    assert result.returncode == 0, result.stdout[-3000:]
    return work


COLUMNS = ("years", "mark", "reasons", "corporate_pac_kept_cents", "aipac_kept_cents", "refunded_cents",
           "udp_for_cents", "outside_for_cents", "outside_against_opponents_cents", "party_outside_cents")


def mark(world, candidate_id: str, kind: str = "current", congress: int = 119) -> dict:
    [row] = query(
        world,
        f"select {', '.join(COLUMNS)} from clean_marks"
        f" where congress = {congress} and candidate_id = '{candidate_id}' and mark_kind = '{kind}'",
    )
    return dict(zip(COLUMNS, row, strict=True))


def test_one_corporate_pac_dollar_kept_breaks_clean(clean_world):
    one_dollar = mark(clean_world, "H6MI04101")
    assert (one_dollar["mark"], one_dollar["reasons"], one_dollar["corporate_pac_kept_cents"]) == (
        "not_clean", "corporate_pac", 100
    )


def test_a_gift_refunded_in_full_is_excused_and_both_rows_reach_the_ledger(clean_world):
    refunded = mark(clean_world, "H6MI05102")
    assert (refunded["mark"], refunded["corporate_pac_kept_cents"], refunded["refunded_cents"]) == (
        "clean", 0, 100_000
    )
    ledger = query(
        clean_world,
        "select donor_kind, donor_committee_id, amount_cents from contributions"
        " where candidate_id = 'H6MI05102' order by amount_cents desc",
    )
    assert ledger == [("committee", CORPORATE_PAC, 100_000), ("refund", CORPORATE_PAC, -100_000)]


def test_a_partial_refund_breaks_clean_for_the_kept_part(clean_world):
    partial = mark(clean_world, "H6XX03003")
    assert (partial["mark"], partial["corporate_pac_kept_cents"], partial["refunded_cents"]) == (
        "not_clean", 150_000, 50_000
    )


def test_an_aipac_earmark_breaks_clean(clean_world):
    earmark = mark(clean_world, "H6MI06104")
    assert (earmark["mark"], earmark["reasons"], earmark["aipac_kept_cents"]) == ("not_clean", "aipac", 25_000)


def test_a_party_committees_spending_shows_but_does_not_break_clean(clean_world):
    party = mark(clean_world, "H6MI07105")
    assert (party["mark"], party["party_outside_cents"], party["outside_for_cents"]) == ("clean", 300_000, 0)


def test_spending_against_an_opponent_counts_for_the_strongest_opponent_only(clean_world):
    winner = mark(clean_world, "H6MI08108", congress=120)
    assert (winner["mark"], winner["reasons"], winner["outside_against_opponents_cents"]) == (
        "not_clean", "outside_against_opponent", 80_000
    )
    third = mark(clean_world, "H6MI08308")
    assert (third["mark"], third["outside_against_opponents_cents"]) == ("clean", 0)


def test_spending_against_the_only_candidate_in_a_race_credits_nobody(clean_world):
    credited = query(
        clean_world,
        "select sum(outside_against_opponents_cents) from clean_marks where congress = 120 and mark_kind = 'current'",
    )
    assert credited == [(70_000 + 80_000,)]


def test_a_member_with_no_money_in_a_window_has_no_money(clean_world):
    assert mark(clean_world, "H6MI09109")["mark"] == "no_money"
    assert mark(clean_world, "H6MI09109", "career")["mark"] == "no_money"


def test_a_2023_aipac_gift_breaks_a_class_3_senators_current_and_career_marks(clean_world):
    current = mark(clean_world, "S2OH00110")
    assert (current["years"], current["mark"], current["aipac_kept_cents"]) == ("2021-2026", "not_clean", 100_000)
    assert mark(clean_world, "S2OH00110", "career")["mark"] == "not_clean"


def test_a_2019_aipac_gift_breaks_only_the_career_mark(clean_world):
    assert mark(clean_world, "S2PA00111")["mark"] == "clean"
    career = mark(clean_world, "S2PA00111", "career")
    assert (career["years"], career["mark"], career["aipac_kept_cents"]) == ("career", "not_clean", 200_000)


def test_every_mark_carries_its_rule_in_plain_words(clean_world):
    assert query(clean_world, "select count(*) from clean_marks where coalesce(rule, '') = ''") == [(0,)]


def test_each_pacs_refund_excuses_only_that_pacs_gift(clean_world):
    two_pacs = mark(clean_world, "H6MI10110")
    assert (two_pacs["mark"], two_pacs["corporate_pac_kept_cents"], two_pacs["refunded_cents"]) == (
        "clean", 0, 80_000
    )


def test_a_refund_of_a_gift_from_before_the_term_does_not_excuse_a_gift_kept_in_it(clean_world):
    current = mark(clean_world, "H6MI11111")
    assert (current["mark"], current["corporate_pac_kept_cents"], current["refunded_cents"]) == (
        "not_clean", 40_000, 0
    )
    career = mark(clean_world, "H6MI11111", "career")
    assert (career["corporate_pac_kept_cents"], career["refunded_cents"]) == (40_000, 40_000)


def test_a_committee_tied_to_two_of_a_members_ids_counts_its_rows_once(clean_world):
    two_ids = mark(clean_world, "H6MI12112")
    assert (two_ids["aipac_kept_cents"], two_ids["refunded_cents"]) == (20_000, 10_000)


def test_each_member_has_one_mark_of_each_kind_per_congress(clean_world):
    assert query(
        clean_world,
        "select count(*) from (select congress, candidate_id, mark_kind from clean_marks group by all having count(*) > 1)",
    ) == [(0,)]


def test_the_published_marks_are_the_rules_marks(clean_world):
    columns = "congress, candidate_id, mark_kind, mark, reasons, corporate_pac_kept_cents, aipac_kept_cents"
    published = query(clean_world, f"select {columns} from member_marks order by all")
    assert published == query(clean_world, f"select {columns} from clean_marks order by all")
    assert published


def test_the_pro_israel_box_counts_aipac_like_the_clean_rule(clean_world):
    rows = query(
        clean_world,
        "select m.candidate_id, m.aipac_kept_cents, coalesce(p.kept_cents, 0) from clean_marks m "
        "left join pro_israel_money p on p.candidate_id = m.candidate_id and p.congress = m.congress "
        "and p.committee_id = 'C00797670' where m.mark_kind = 'current' and m.aipac_kept_cents > 0",
    )
    assert rows
    assert all(clean == box for _, clean, box in rows), rows


def test_the_pro_israel_box_lists_only_money_from_listed_pacs(clean_world):
    listed = {row[0] for row in query(clean_world, "select committee_id from pro_israel_pacs")}
    boxed = {row[0] for row in query(clean_world, "select distinct committee_id from pro_israel_money")}
    assert boxed <= listed
    assert query(clean_world, "select count(*) from pro_israel_money where kept_cents < 0 or helped_cents < 0") == [(0,)]


def test_outside_money_reads_for_and_against_the_member_through_the_strongest_opponent(clean_world):
    [(for_cents, against_cents)] = query(
        clean_world,
        "select for_cents, against_cents from outside_money"
        " where congress = 120 and candidate_id = 'H6MI08108' and mark_kind = 'current'",
    )
    assert (for_cents, against_cents) == (80_000, 20_000 + 15_000 + 5_000)


def test_pro_israel_against_counts_spending_against_the_member_and_gifts_to_their_rival(clean_world):
    [(kept, helped, against)] = query(
        clean_world,
        "select kept_cents, helped_cents, against_cents from pro_israel_money"
        f" where congress = 120 and candidate_id = 'H6MI08108' and committee_id = '{AIPAC}'",
    )
    assert (kept, helped, against) == (0, 0, 5_000 + 12_000)
