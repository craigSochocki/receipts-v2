"""The explore file: every seat of the current Congress with its money, for the filter chips.

The live-layer plan's Task 4.
"""

import json

import pytest
from dbt_runner import build, copy_fixtures, query

from model.screens import SCREENS
from publish.check import check_screen

pytestmark = pytest.mark.dbt

AS_OF = "2026-12-07"

# A placeholder $1,000 gift AIPAC passed on to MI-01's committee, filed as an individual gift (15E).
AIPAC_EARMARK = (
    "C90000001|N|Q3|P2026|202610159001|15E|IND|PLACEHOLDER, PAT|PLACEHOLDER CITY|MI|48220"
    "|PLACEHOLDER EMPLOYER|PLACEHOLDER OCCUPATION|09152026|1000|C00797670|SA11AI.1|931|||47000000000000001"
)


@pytest.fixture(scope="module")
def explored(tmp_path_factory):
    work = tmp_path_factory.mktemp("explore")
    raw = copy_fixtures(work)
    with (raw / "2026" / "indiv" / "itcont.txt").open("a") as file:
        file.write(AIPAC_EARMARK + "\n")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("RECEIPTS_AS_OF", AS_OF)
        result = build(raw, work)
    assert result.returncode == 0, result.stdout[-3000:]
    [(path, body)] = query(work, "select path, body from explore_screen")
    check_screen(SCREENS["explore_screen"], path, body)
    return work, json.loads(body)


def seat(screen: dict, chamber: str, name: str) -> dict:
    [line] = [s for s in screen["seats"] if (s["chamber"], s["seat"]) == (chamber, name)]
    return line


def test_the_file_carries_every_seat_of_the_incoming_congress(explored):
    _, screen = explored
    assert screen["schema"] == "explore/1" and screen["congress"] == 120
    counts = {chamber: sum(s["chamber"] == chamber for s in screen["seats"]) for chamber in "HS"}
    assert counts == {"H": 435, "S": 100}


def test_a_won_seat_carries_its_money_blocs_and_marks(explored):
    _, screen = explored
    line = seat(screen, "H", "MI-01")
    assert (line["candidate_id"], line["party"]) == ("H6XX01001", "Democrat")
    money = (line["individual_itemized_cents"], line["individual_unitemized_cents"], line["committee_contributions_cents"])
    assert money == (280050 + 100000, 120025, 600000)
    assert line["aipac_earmark_cents"] == 100000
    blocs = [(b["bloc"], b["amount_cents"]) for b in line["blocs"]]
    assert blocs == [("aipac", 500000), ("corporate_pac", 100000)]
    assert (line["current_mark"], line["career_mark"]) == ("not_clean", "not_clean")


def test_a_seat_with_no_money_has_null_amounts_not_zero(explored):
    _, screen = explored
    line = seat(screen, "H", "TX-01")
    assert line["candidate_id"] is None
    money = (line["individual_itemized_cents"], line["individual_unitemized_cents"], line["committee_contributions_cents"])
    assert money == (None, None, None)
    assert line["aipac_earmark_cents"] is None
    assert line["blocs"] == []


def test_every_seats_money_matches_its_candidates_totals(explored):
    work, screen = explored
    rows = query(
        work,
        "select candidate_id, individual_itemized_cents, individual_unitemized_cents, committee_contributions_cents"
        " from candidate_totals",
    )
    totals = {candidate: tuple(money) for candidate, *money in rows}
    for line in screen["seats"]:
        expected = totals.get(line["candidate_id"], (None, None, None))
        money = (line["individual_itemized_cents"], line["individual_unitemized_cents"], line["committee_contributions_cents"])
        assert money == expected, line["seat"]


def test_the_figures_add_up_the_seats(explored):
    _, screen = explored
    figures = {figure["key"]: figure["value"] for figure in screen["figures"]}
    house = [s["individual_itemized_cents"] for s in screen["seats"] if s["chamber"] == "H"]
    assert figures["house:individual_cents"] == sum(v for v in house if v is not None)
    assert figures["bloc:aipac"] == sum(
        b["amount_cents"] for s in screen["seats"] for b in s["blocs"] if b["bloc"] == "aipac"
    )
