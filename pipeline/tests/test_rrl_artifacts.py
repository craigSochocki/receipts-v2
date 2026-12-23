"""RRL artifact generators (RRL.md build steps 3-4): the published
registration, D1 schema entry, views entry and ask-samples entry
per publish factor, plus the verdict spec JSON and method text.

The generated artifacts for the fixture ruleset are checked in
under fixtures/rrl/generated/; the snapshot tests are the
regenerate-and-diff guardrail. The D1 and views artifacts are
also cross-checked against model.d1 itself: what the generator
emits for the fixture must be byte-identical to what the real
tooling will emit for the generated registration at pilot time.
"""

import importlib.util
import json
from pathlib import Path

from model.d1 import D1Table, create_table, create_view, views_json
from rrl import generate_artifacts_for_files, parse, validate_spec
from rrl.__main__ import main as cli_main
from rrl.artifacts import splice_ask_samples

FIXTURES = Path(__file__).parent / "fixtures" / "rrl"
GENERATED = FIXTURES / "generated"
BAD = FIXTURES / "bad"
RULESET = [
    FIXTURES / name
    for name in ("funding.rrl", "votes.rrl", "verdict.rrl", "promises.rrl", "conduct.rrl")
]
ASK_SAMPLES = Path(__file__).parents[1] / "dbt" / "models" / "screens" / "ask_samples.sql"


def test_funding_artifacts_cover_the_remaining_compile_surface():
    errors, _warnings, outputs = generate_artifacts_for_files([FIXTURES / "funding.rrl"])
    assert errors == [], "\n".join(str(e) for e in errors)
    assert sorted(outputs) == [
        "funding.ask_samples.sql",
        "funding.d1.sql",
        "funding.published.py",
        "funding.views.json",
        "method.md",
    ]
    assert outputs["funding.d1.sql"].startswith("CREATE TABLE IF NOT EXISTS member_funding (")
    assert "ask_member_funding" in outputs["funding.views.json"]


def test_generated_artifacts_match_the_checked_in_files():
    errors, _warnings, outputs = generate_artifacts_for_files(RULESET)
    assert errors == []
    for name, content in outputs.items():
        checked_in = (GENERATED / name).read_text()
        assert content == checked_in, f"{name} is stale; regenerate it with python -m rrl artifacts"


def test_artifact_generation_is_deterministic():
    _e1, _w1, first = generate_artifacts_for_files(RULESET)
    _e2, _w2, second = generate_artifacts_for_files(RULESET)
    assert first == second


def test_invalid_rule_generates_no_artifacts():
    errors, _warnings, outputs = generate_artifacts_for_files([BAD / "mixed_units.rrl"])
    assert errors
    assert outputs == {}


def test_publish_block_without_a_score_generates_no_artifacts():
    errors, _warnings, outputs = generate_artifacts_for_files([FIXTURES / "no_score.rrl"])
    assert errors
    assert "no score to publish" in str(errors[0])
    assert outputs == {}


def _generated_registration():
    spec = importlib.util.spec_from_file_location(
        "funding_published", GENERATED / "funding.published.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    [(table, row)] = module.PUBLISHED.items()
    return table, row


def test_d1_entry_matches_what_model_d1_emits_for_the_registration():
    table, row = _generated_registration()
    expected = create_table(table, row) + "\n\n" + create_view(table, row) + "\n"
    assert (GENERATED / "funding.d1.sql").read_text() == expected


def test_views_entry_matches_what_model_d1_emits_for_the_registration():
    table, row = _generated_registration()
    assert (GENERATED / "funding.views.json").read_text() == views_json({table: D1Table(row)})


def test_ask_samples_splice_is_idempotent_on_a_copy_of_the_real_map():
    parsed = parse((FIXTURES / "funding.rrl").read_text(), "funding.rrl")
    block = parsed.blocks[0]
    spliced = splice_ask_samples(ASK_SAMPLES.read_text(), block)
    assert spliced.count("'member_funding': none,") == 1
    assert splice_ask_samples(spliced, block) == spliced
    # The funding pilot (step 5) spliced the entry into the real map;
    # it is there exactly once, which is what makes the splice above
    # a no-op.
    assert ASK_SAMPLES.read_text().count("'member_funding': none,") == 1


def test_verdict_spec_carries_the_locked_verdict():
    errors, _warnings, outputs = generate_artifacts_for_files(RULESET)
    assert errors == []
    spec = json.loads(outputs["verdict_spec.json"])
    assert validate_spec(spec) == []
    assert spec["schema"] == "verdict-spec/1"
    assert spec["roster"] == [
        {"name": "funding", "status": "scored"},
        {"name": "votes", "status": "scored"},
        {"name": "promises", "status": "not_scored"},
        {"name": "conduct", "status": "not_scored"},
    ]
    inputs = {decl["name"]: decl for decl in spec["inputs"]}
    assert inputs["money"]["default"] == "a_lot"
    assert [stop["weight"] for stop in inputs["money"]["stops"]] == [0, 15, 35, 55]
    assert inputs["issues"]["stops"] == {"range": [0, 4]}
    assert all(decl["retention"] == "local_only" for decl in spec["inputs"])
    assert spec["blend"]["renormalize_when"] == {
        "funding": ["null", "absent"],
        "votes": ["null", "absent"],
    }
    assert {limit["name"]: limit["at_most"] for limit in spec["limits"]} == {
        "procedural_share": 0.25,
        "procedural_stamp_effect": 1,
    }
    assert spec["maps"]["tier_weight"]["recommit"] == 0.35
    stamps = {stamp["label"]: stamp for stamp in spec["stamps"]}
    assert stamps["EARNED IT"]["above"] == 85
    assert stamps["ON NOTICE"]["between"] == [50, 85]
    assert stamps["NOT FOR YOU"]["below"] == 50


def test_method_text_is_generated_from_explains_and_whys():
    errors, _warnings, outputs = generate_artifacts_for_files(RULESET)
    assert errors == []
    method = outputs["method.md"]
    assert "[dirty_share: a percent] of [money_raised: dollars and cents]" in method
    assert "tier_weight.cloture_passage = 0.5" in method
    assert "procedural votes inform the factor; they never dominate it" in method
    assert "## Promises (not scored)" in method
    assert "EARNED IT — blend > 85" in method


def test_cli_artifacts_writes_outputs(tmp_path):
    args = [str(path) for path in RULESET] + ["--out", str(tmp_path)]
    assert cli_main(["artifacts"] + args) == 0
    assert (tmp_path / "verdict_spec.json").exists()
    assert (tmp_path / "funding.d1.sql").exists()


def test_cli_artifacts_on_a_bad_rule_writes_nothing(tmp_path):
    args = [str(BAD / "mixed_units.rrl"), "--out", str(tmp_path)]
    assert cli_main(["artifacts"] + args) == 1
    assert list(tmp_path.iterdir()) == []
