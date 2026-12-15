"""Votes plan Task 5, PR 3: client_funders and bill_lobbying. The fixture world's PAC C90000101 is sponsored by
"PLACEHOLDER CORPORATION" and gave to candidates; its lobbying clients are added here."""

import json

import pytest
from dbt_runner import build, copy_fixtures, copy_project, copy_rules, query

pytestmark = pytest.mark.dbt

QUARTER = "2026/lda_filings/2025_first_quarter"


# The tables these tests read; their builds make only these and what feeds them.
READS = ("+client_funders", "+bill_lobbying")


def filing(n: int, client: str, description: str) -> dict:
    uuid = f"20000000-0000-0000-0000-{n:012d}"
    return {
        "filing_uuid": uuid,
        "filing_type": "Q1",
        "filing_year": 2025,
        "filing_period": "first_quarter",
        "dt_posted": "2025-04-11T10:00:00-04:00",
        "income": None,
        "expenses": "1000.00",
        "filing_document_url": f"https://lda.gov/filings/public/filing/{uuid}/print/",
        "registrant": {"id": 300 + n, "name": "PLACEHOLDER LOBBY"},
        "client": {"id": 400 + n, "name": client},
        "lobbying_activities": [{"general_issue_code": "TAX", "description": description}],
    }


def world(tmp_path, *filings: dict):
    raw = copy_fixtures(tmp_path)
    page = {"count": len(filings), "next": None, "previous": None, "results": list(filings)}
    (raw / QUARTER / "page-0002.json").write_text(json.dumps(page))
    return raw


def funders(work) -> list[tuple]:
    return query(work, "select client_name, committee_id, matched_by from client_funders order by 1, 2")


def test_a_client_named_as_a_pacs_sponsor_matches_up_to_case_and_punctuation_and_nothing_fuzzier(tmp_path):
    raw = world(
        tmp_path,
        filing(1, "Placeholder Corporation.", "S. 9999"),
        filing(2, "PLACEHOLDER CORPORATION, INC.", "S. 9999"),
        filing(3, "UNRELATED CLIENT LLC", "S. 9999"),
    )
    assert build(raw, tmp_path / "work", select=READS).returncode == 0
    assert funders(tmp_path / "work") == [("Placeholder Corporation.", "C90000101", "connected_org")]


def test_a_funders_bill_lobbying_row_lists_the_filings_behind_it(tmp_path):
    raw = world(
        tmp_path,
        filing(1, "PLACEHOLDER CORPORATION", "S. 9999"),
        filing(2, "PLACEHOLDER CORPORATION", "the Placeholder Act of 2026"),
        filing(3, "PLACEHOLDER CORPORATION", "an unrelated matter"),
        filing(4, "UNRELATED CLIENT LLC", "S. 9999"),
    )
    assert build(raw, tmp_path / "work", select=READS).returncode == 0
    rows = query(
        tmp_path / "work",
        "select bill_key, committee_id, client_name, filing_count, filing_uuids from bill_lobbying",
    )
    assert rows == [
        (
            "119-s-9999",
            "C90000101",
            "PLACEHOLDER CORPORATION",
            2,
            ["20000000-0000-0000-0000-000000000001", "20000000-0000-0000-0000-000000000002"],
        )
    ]


def test_an_override_row_wins_over_the_clients_own_match(tmp_path):
    raw = world(tmp_path, filing(1, "PLACEHOLDER CORPORATION", "S. 9999"), filing(2, "A DIFFERENT NAME INC", "S. 9999"))
    rules = copy_rules(tmp_path)
    with (rules / "seeds" / "lobbying_client_overrides.csv").open("a") as file:
        file.write("PLACEHOLDER CORPORATION,C90000102,fixture: its other PAC,Craig,2026-12-09\n")
        file.write("A DIFFERENT NAME INC,C90000101,fixture: renamed sponsor,Craig,2026-12-09\n")
    result = build(raw, tmp_path / "work", project=copy_project(tmp_path, rules), select=READS)
    assert result.returncode == 0, result.stdout
    assert funders(tmp_path / "work") == [
        ("A DIFFERENT NAME INC", "C90000101", "override"),
        ("PLACEHOLDER CORPORATION", "C90000102", "override"),
    ]
