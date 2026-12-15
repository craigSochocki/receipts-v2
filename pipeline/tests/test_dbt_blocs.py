import json
from pathlib import Path

import pytest
from dbt_runner import FIXTURES, build, copy_project, copy_rules, query

from fec.committee_reader import read_committees

pytestmark = pytest.mark.dbt


# The tables these tests read and the checks they expect to fail; their builds make only these and what feeds them.
READS = ("+donor_blocs", "+candidate_bloc_money", "+assert_no_unruled_bloc_overlap")


def test_each_bloc_match_carries_its_rule(built):
    rows = set(query(built, "select donor_committee_id, bloc, rule from donor_blocs"))
    assert rows == {
        ("C00797670", "aipac", "listed as AIPAC in named_committees"),
        ("C90000101", "corporate_pac", "PAC sponsored by a corporation"),
    }


def test_corporate_pac_rule_matches_the_python_rule(built):
    sql = {r[0] for r in query(built, "select donor_committee_id from donor_blocs where bloc = 'corporate_pac'")}
    committees = read_committees(FIXTURES / "2026" / "cm" / "cm.txt")
    python = {c.id.value for c in committees if c.is_corporate_pac()}
    assert sql == python


def test_bloc_money_per_candidate(built):
    rows = set(query(built, "select candidate_id, bloc, amount_cents, contribution_count from candidate_bloc_money"))
    assert rows == {
        ("H6XX01001", "aipac", 500000, 1),
        ("H6XX01001", "corporate_pac", 100000, 1),
        ("H6XX03003", "corporate_pac", 200000, 1),
        ("H6XX04004", "corporate_pac", 150000, 1),
    }


def test_every_bloc_rule_feeds_donor_blocs(built):
    manifest = json.loads((built / "target" / "manifest.json").read_text())
    tagged = {key for key, node in manifest["nodes"].items() if "bloc_rule" in node["tags"]}
    used = set(manifest["nodes"]["model.receipts.donor_blocs"]["depends_on"]["nodes"])
    assert tagged and tagged == used


def test_unruled_overlap_blocks_the_build(tmp_path):
    rules = copy_rules(tmp_path)
    add_named_committee(rules, "aipac", "C90000101")
    result = build(FIXTURES, tmp_path, project=copy_project(tmp_path, rules), select=READS)
    assert result.returncode != 0
    assert "FAIL 1 assert_no_unruled_bloc_overlap" in result.stdout


def test_a_listed_overlap_passes(tmp_path):
    rules = copy_rules(tmp_path)
    add_named_committee(rules, "aipac", "C90000101")
    allow_overlap(rules, "aipac", "corporate_pac", reason="fixture")
    result = build(FIXTURES, tmp_path, project=copy_project(tmp_path, rules), select=READS)
    assert result.returncode == 0, result.stdout


def add_named_committee(rules: Path, key: str, committee_id: str) -> None:
    with (rules / "seeds" / "named_committees.csv").open("a") as file:
        file.write(f"{key},{committee_id},PLACEHOLDER\n")


def allow_overlap(rules: Path, bloc_a: str, bloc_b: str, reason: str) -> None:
    with (rules / "seeds" / "bloc_overlaps_allowed.csv").open("a") as file:
        file.write(f"{bloc_a},{bloc_b},{reason},PLACEHOLDER,2026-12-06\n")
