from pathlib import Path

import pytest
from dbt_runner import FIXTURES, build, copy_project
from yaml import safe_load

from model.dbt_contracts import contracts_yaml
from model.published import PUBLISHED, CandidateTotals, Contribution

CONTRACTS = Path(__file__).parents[1] / "dbt" / "models" / "published" / "_contracts.yml"


def test_optional_fields_are_nullable_and_others_not():
    yaml = safe_load(contracts_yaml({"candidate_totals": CandidateTotals}))
    [model] = yaml["models"]
    tests = {c["name"]: c.get("data_tests", []) for c in model["columns"]}
    assert tests["candidate_id"] == ["not_null"]
    assert tests["individual_itemized_cents"] == []


def test_contracts_are_enforced_with_dbt_types():
    yaml = safe_load(contracts_yaml({"candidate_totals": CandidateTotals}))
    [model] = yaml["models"]
    assert model["config"] == {"contract": {"enforced": True}}
    types = {c["name"]: c["data_type"] for c in model["columns"]}
    assert types == {
        "candidate_id": "varchar",
        "office": "varchar",
        "individual_itemized_cents": "bigint",
        "individual_unitemized_cents": "bigint",
        "fec_summary_status": "varchar",
        "committee_contributions_cents": "bigint",
        "as_of": "date",
        "rows_thru": "date",
    }


def test_committed_contracts_match_the_classes():
    assert CONTRACTS.read_text() == contracts_yaml(PUBLISHED)


def test_annotated_fields_add_their_tests():
    yaml = safe_load(contracts_yaml({"contributions": Contribution}))
    [model] = yaml["models"]
    source_id = next(c for c in model["columns"] if c["name"] == "source_id")
    assert source_id["data_tests"] == ["not_null", "unique"]
    assert model["description"].startswith("One row per filed contribution")


@pytest.mark.dbt
def test_a_column_that_drifts_from_its_class_blocks_the_build(tmp_path):
    project = copy_project(tmp_path)
    model = project / "models" / "published" / "committees.sql"
    model.write_text(model.read_text().replace("max(designation) as designation", "max(designation) as code"))
    result = build(FIXTURES, tmp_path, project=project)
    assert result.returncode != 0
    assert "This model has an enforced contract that failed" in result.stdout
