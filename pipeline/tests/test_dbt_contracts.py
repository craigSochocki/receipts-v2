from pathlib import Path

from yaml import safe_load

from model.dbt_contracts import contracts_yaml
from model.published import PUBLISHED, HouseCandidateTotals, HouseContribution

CONTRACTS = Path(__file__).parents[1] / "dbt" / "models" / "published" / "_contracts.yml"


def test_optional_fields_are_nullable_and_others_not():
    yaml = safe_load(contracts_yaml({"house_candidate_totals": HouseCandidateTotals}))
    [model] = yaml["models"]
    tests = {c["name"]: c.get("data_tests", []) for c in model["columns"]}
    assert tests["candidate_id"] == ["not_null"]
    assert tests["individual_itemized_cents"] == []


def test_contracts_are_enforced_with_dbt_types():
    yaml = safe_load(contracts_yaml({"house_candidate_totals": HouseCandidateTotals}))
    [model] = yaml["models"]
    assert model["config"] == {"contract": {"enforced": True}}
    types = {c["name"]: c["data_type"] for c in model["columns"]}
    assert types == {
        "candidate_id": "varchar",
        "individual_itemized_cents": "bigint",
        "committee_contributions_cents": "bigint",
        "as_of": "date",
    }


def test_committed_contracts_match_the_classes():
    assert CONTRACTS.read_text() == contracts_yaml(PUBLISHED)


def test_annotated_fields_add_their_tests():
    yaml = safe_load(contracts_yaml({"house_contributions": HouseContribution}))
    [model] = yaml["models"]
    source_id = next(c for c in model["columns"] if c["name"] == "source_id")
    assert source_id["data_tests"] == ["not_null", "unique"]
    assert model["description"].startswith("One row per filed contribution")

