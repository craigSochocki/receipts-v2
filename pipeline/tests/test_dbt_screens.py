import json

import pytest
from dbt_runner import query

from model.screens import SCREENS
from publish.check import check_screen

pytestmark = pytest.mark.dbt


def test_every_house_candidate_has_a_member_file(built):
    candidates = {row[0] for row in query(built, "select candidate_id from house_candidates")}
    assert paths(built, "member_screens") == {f"members/{candidate}.json" for candidate in candidates}


def test_every_screen_file_passes_the_publish_check(built):
    for model, screen in SCREENS.items():
        if exists(built, model):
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


def exists(built, model: str) -> bool:
    return bool(query(built, f"select 1 from information_schema.tables where table_name = '{model}'"))
