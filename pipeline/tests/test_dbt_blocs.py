import json

import pytest
from dbt_runner import FIXTURES, query

from fec.committee_reader import read_committees

pytestmark = pytest.mark.dbt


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
    rows = set(query(built, "select candidate_id, bloc, amount_cents, contribution_count from house_candidate_bloc_money"))
    assert rows == {
        ("H6XX01001", "aipac", 500000, 1),
        ("H6XX01001", "corporate_pac", 100000, 1),
        ("H6XX03003", "corporate_pac", 200000, 1),
    }


def test_every_bloc_rule_feeds_donor_blocs(built):
    manifest = json.loads((built / "target" / "manifest.json").read_text())
    tagged = {key for key, node in manifest["nodes"].items() if "bloc_rule" in node["tags"]}
    used = set(manifest["nodes"]["model.receipts.donor_blocs"]["depends_on"]["nodes"])
    assert tagged and tagged == used
