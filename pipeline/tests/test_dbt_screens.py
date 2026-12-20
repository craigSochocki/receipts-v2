import json
from pathlib import Path

import pytest
from dbt_runner import build, copy_fixtures, query

from model.screens import SCREENS
from publish.check import check_screen

pytestmark = pytest.mark.dbt

# explainers_screen is in SCREENS but is not a dbt model: explainers.publish_screen builds
# it after the nightly's collect step. Its files are checked in test_explainers_publish_screen.
NOT_DBT = {"explainers_screen"}


def test_every_house_candidate_has_a_member_file(built):
    candidates = {row[0] for row in query(built, "select candidate_id from candidates")}
    assert paths(built, "member_screens") == {f"members/{candidate}.json" for candidate in candidates}


def test_every_screen_file_passes_the_publish_check(built):
    for model, screen in SCREENS.items():
        if model in NOT_DBT:
            continue
        for path, body in query(built, f"select path, body from {model}"):
            check_screen(screen, path, body)


def test_a_member_with_no_money_shows_dashes_not_zero(built):
    member = screen_file(built, "member_screens", "members/H6XX02002.json")
    assert figure_values(member) == {"individual_itemized_cents": None, "committee_contributions_cents": None}
    assert member["filed_thru"] is None and member["summary_as_of"] is None
    assert member["blocs"] == [] and member["ledger_pages"] == []


def test_a_member_file_carries_both_dates_its_mark_and_its_blocs(built):
    member = screen_file(built, "member_screens", "members/H6XX01001.json")
    assert (member["filed_thru"], member["summary_as_of"], member["summary_status"]) == ("2026-03-21", "2026-03-31", "matches")
    assert figure_values(member) == {
        "individual_itemized_cents": 280050,
        "committee_contributions_cents": 600000,
        "bloc:aipac": 500000,
        "bloc:corporate_pac": 100000,
    }
    assert [line["bloc"] for line in member["blocs"]] == ["aipac", "corporate_pac"]


def paths(built, model: str) -> set[str]:
    return {row[0] for row in query(built, f"select path from {model}")}


def screen_file(built, model: str, path: str) -> dict:
    [(body,)] = query(built, f"select body from {model} where path = '{path}'")
    return json.loads(body)


def figure_values(screen: dict) -> dict:
    return {figure["key"]: figure["value"] for figure in screen["figures"]}



def test_ledger_rows_keep_source_ids_and_city_but_not_zip_or_state(built):
    for row in ledger_rows(built, "H6XX01001"):
        assert row["source_id"] and "city" in row
        assert "zip_code" not in row and "state" not in row


def test_refunds_and_memos_appear_on_the_ledger_as_filed(built):
    rows = {row["source_id"]: row for row in ledger_rows(built, "H6XX01001")}
    assert rows["4000000000000000002"]["amount_cents"] == -10000
    assert rows["4000000000000000003"]["is_memo"] is True


def test_committee_gifts_carry_their_blocs(built):
    rows = {row["source_id"]: row for row in ledger_rows(built, "H6XX01001")}
    assert rows["4100000000000000001"]["blocs"] == ["aipac"]
    assert rows["4000000000000000001"]["blocs"] == []


def test_pages_cut_at_one_thousand_rows(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_gifts(raw, count=1001, file_number="9000777")
    assert build(raw, tmp_path).returncode == 0
    pages = dict(query(tmp_path, "select page, row_count from ledger_pages where file_number = '9000777'"))
    assert pages == {1: 1000, 2: 1}


def test_a_new_filing_leaves_earlier_pages_byte_identical(built, tmp_path):
    before = dict(query(built, "select path, body from ledger_pages"))
    raw = copy_fixtures(tmp_path)
    append_gifts(raw, count=3, file_number="9000778")
    assert build(raw, tmp_path).returncode == 0
    after = dict(query(tmp_path, "select path, body from ledger_pages"))
    assert {path: after[path] for path in before} == before
    assert len(after) == len(before) + 1


def test_the_member_file_lists_every_ledger_page(built):
    member = screen_file(built, "member_screens", "members/H6XX01001.json")
    listed = {ref["path"] for ref in member["ledger_pages"]}
    assert listed == {path for path in paths(built, "ledger_pages") if path.startswith("ledger/H6XX01001/")}
    assert sum(ref["rows"] for ref in member["ledger_pages"]) == len(ledger_rows(built, "H6XX01001"))


def ledger_rows(built, candidate_id: str) -> list[dict]:
    bodies = query(built, f"select body from ledger_pages where candidate_id = '{candidate_id}'")
    return [row for (body,) in bodies for row in json.loads(body)["rows"]]


def append_gifts(raw: Path, count: int, file_number: str) -> None:
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    template = indiv.read_text().splitlines()[0].split("|")
    lines = []
    for n in range(count):
        fields = list(template)
        fields[17], fields[20] = file_number, f"49{file_number}{n:08d}"
        lines.append("|".join(fields))
    with indiv.open("a") as file:
        file.write("\n".join(lines) + "\n")


def test_story_money_adds_up_and_carries_both_dates(built):
    story = screen_file(built, "story_screen", "story.json")
    assert story["individual_cents"] == 280050 + 0 + 40000
    assert story["committee_cents"] == 600000 + 200000 + 150000
    assert {line["party"]: line["amount_cents"] for line in story["parties"]} == {
        "DEM": 280050 + 600000 + 0 + 200000 + 40000 + 150000,
        "REP": None,
    }
    assert (story["filed_thru"], story["summary_as_of"]) == ("2026-03-24", "2026-03-31")


def test_a_donor_file_lists_who_got_its_money_and_its_blocs(built):
    donor = screen_file(built, "donor_screens", "donors/C90000101.json")
    assert donor["blocs"] == [{"bloc": "corporate_pac", "rule": "PAC sponsored by a corporation"}]
    assert [(r["candidate_id"], r["amount_cents"]) for r in donor["recipients"]] == [
        ("H6XX03003", 200000),
        ("H6XX04004", 150000),
        ("H6XX01001", 100000),
    ]
    assert figure_values(donor) == {"given_cents": 450000}


def test_blanks_fec_filed_stay_null_and_reach_the_screens_as_null(tmp_path):
    raw = copy_fixtures(tmp_path)
    candidates = raw / "2026" / "cn" / "cn.txt"
    filed = candidates.read_text().replace(
        "H6XX04004|PLACEHOLDER, DANA|DEM|2026|MI|H|04|", "H6XX04004|||2026|MI|H||"
    )
    candidates.write_text(filed)
    result = build(raw, tmp_path)
    assert result.returncode == 0, result.stdout
    row = query(
        tmp_path,
        "select filed_name, display_name, party, state, district"
        " from candidates where candidate_id = 'H6XX04004'",
    )
    assert row == [(None, None, None, "MI", None)]
    for model, screen in SCREENS.items():
        if model in NOT_DBT:
            continue
        for path, body in query(tmp_path, f"select path, body from {model}"):
            check_screen(screen, path, body)
    member = screen_file(tmp_path, "member_screens", "members/H6XX04004.json")
    assert (member["display_name"], member["party"], member["district"]) == (None, None, None)
    story = screen_file(tmp_path, "story_screen", "story.json")
    assert None in {line["party"] for line in story["parties"]}
    assert "Money to party not filed" in {figure["label"] for figure in story["figures"]}


def test_a_members_top_donors_net_refunds_leave_out_memos_and_carry_blocs(built):
    donors = screen_file(built, "member_screens", "members/H6XX01001.json")["top_donors"]
    assert [(d["name"], d["kind"], d["amount_cents"], d["blocs"]) for d in donors] == [
        ("PLACEHOLDER TRACKED PAC", "committee", 500000, ["aipac"]),
        ('O"BRIEN, PAT', "individual", 250050, []),
        ("PLACEHOLDER CORPORATION PAC", "committee", 100000, ["corporate_pac"]),
        ("PLACEHOLDER, RILEY", "individual", 30000, []),
    ]
    assert not any(donor["name"].startswith("PLACEHOLDER, JORDAN") for donor in donors)  # refunded, nets below zero


def test_a_member_with_no_gifts_has_no_top_donors(built):
    assert screen_file(built, "member_screens", "members/H6XX02002.json")["top_donors"] == []
