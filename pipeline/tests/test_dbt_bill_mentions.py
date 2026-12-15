"""Votes plan Task 5, PR 2: rules/models/lobbying/bill_mentions.sql, on the fixture world's placeholder bill
(S. 9999, short title "Placeholder Act of 2026") and a House twin (H.R. 9999) added here."""

import json
import re

import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt

QUARTER = "2026/lda_filings/2025_first_quarter"


# The tables these tests read; their builds make only these and what feeds them.
READS = ("+bill_mentions",)


def filing(n: int, *descriptions: str, posted: str = "2025-04-11") -> dict:
    uuid = f"10000000-0000-0000-0000-{n:012d}"
    return {
        "filing_uuid": uuid,
        "filing_type": "Q1",
        "filing_year": 2025,
        "filing_period": "first_quarter",
        "dt_posted": f"{posted}T10:00:00-04:00",
        "income": None,
        "expenses": "1000.00",
        "filing_document_url": f"https://lda.gov/filings/public/filing/{uuid}/print/",
        "registrant": {"id": 100 + n, "name": "PLACEHOLDER LOBBY"},
        "client": {"id": 200 + n, "name": f"PLACEHOLDER CLIENT {n}"},
        "lobbying_activities": [{"general_issue_code": "TAX", "description": text} for text in descriptions],
    }


def mentions_of(descriptions: list[str], tmp_path) -> dict[int, list[tuple[str, str]]]:
    """Each description in a filing of its own, with a House twin bill known; its mentions by filing number."""
    raw = copy_fixtures(tmp_path)
    twin = (raw / "2026/govinfo_bills/119/s/BILLSTATUS-119s9999.xml").read_text()
    twin = twin.replace("<type>S</type>", "<type>HR</type>").replace("Placeholder Act of 2026", "House Twin Act of 2026")
    (raw / "2026/govinfo_bills/119/hr").mkdir()
    (raw / "2026/govinfo_bills/119/hr/BILLSTATUS-119hr9999.xml").write_text(twin)
    filings = [filing(n, text) for n, text in enumerate(descriptions, start=1)]
    page = {"count": len(filings), "next": None, "previous": None, "results": filings}
    (raw / QUARTER / "page-0002.json").write_text(json.dumps(page))
    work = tmp_path / "work"
    assert build(raw, work, select=READS).returncode == 0
    found: dict[int, list[tuple[str, str]]] = {}
    for uuid, key, rule in query(work, "select filing_uuid, bill_key, matched_by from bill_mentions order by 1, 2"):
        match = re.fullmatch(r"10000000-0000-0000-0000-(\d{12})", uuid)
        if match:
            found.setdefault(int(match.group(1)), []).append((key, rule))
    return found


def test_a_bill_number_reads_the_same_however_it_is_printed_and_a_2025_filing_is_the_119th(tmp_path):
    found = mentions_of(
        ["S. 9999", "S 9999", "S.9999 and more", "H.R. 9999", "H. R. 9999", "HR9999", "hr 9999", "see (H.R.9999)"],
        tmp_path,
    )
    assert found == {
        1: [("119-s-9999", "number")],
        2: [("119-s-9999", "number")],
        3: [("119-s-9999", "number")],
        4: [("119-hr-9999", "number")],
        5: [("119-hr-9999", "number")],
        6: [("119-hr-9999", "number")],
        7: [("119-hr-9999", "number")],
        8: [("119-hr-9999", "number")],
    }


def test_text_that_only_looks_like_a_bill_number_is_not_one(tmp_path):
    found = mentions_of(
        ["U.S. 9999 exports", "TAXES 9999", "this s. 9999 lower case", "S. 9998 is no bill we hold", "H.R. 123456"],
        tmp_path,
    )
    assert found == {}


def test_an_exact_short_title_matches_up_to_case_and_punctuation_and_a_near_one_does_not(tmp_path):
    found = mentions_of(
        [
            "Placeholder Act of 2026",
            "the PLACEHOLDER ACT, OF 2026 and more",
            "Placeholder Act of 2025",
            "Placeholder Acts of 2026",
            "Placeholder Act",
        ],
        tmp_path,
    )
    assert found == {1: [("119-s-9999", "short_title")], 2: [("119-s-9999", "short_title")]}


def test_a_filing_that_matches_both_ways_shows_the_number_rule_once(tmp_path):
    assert mentions_of(["S. 9999, the Placeholder Act of 2026"], tmp_path) == {1: [("119-s-9999", "number")]}
