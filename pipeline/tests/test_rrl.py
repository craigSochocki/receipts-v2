"""RRL parser + validator (RRL.md build step 2: no generation yet)."""

import json
from pathlib import Path

import pytest

from rrl import from_manifest, parse, validate_file, validate_ruleset, validate_source
from rrl.__main__ import main as cli_main

FIXTURES = Path(__file__).parent / "fixtures" / "rrl"
BAD = FIXTURES / "bad"

VALID = ["funding.rrl", "votes.rrl", "verdict.rrl", "promises.rrl", "conduct.rrl", "hatch.rrl"]

# One negative fixture per validator rule, with the message it must carry.
NEGATIVE = {
    "mixed_units.rrl": "can't add score to cents",
    "unknown_field.rrl": "unknown field marks.donor_money",
    "share_to_cents.rrl": "a share can never be published as money",
    "share_to_score.rrl": "a share is not a score until it is converted",
    "missing_explain.rrl": "has no explain",
    "missing_why.rrl": "map entry passage has no why",
    "map_no_default.rrl": "has no _ default",
    "missing_header.rrl": "has no version",
    "verdict_missing_absent.rrl": "never says what happens when funding is absent",
    "retention_server.rrl": "declares retention = server",
    "raw_sql_no_reason.rrl": "raw_sql has no reason",
    "unknown_function.rrl": "function smooth is not in the language",
    "window_total_call.rrl": "window_total(...) is no longer the spelling",
    "syntax_error.rrl": "unexpected",
}


@pytest.mark.parametrize("name", VALID)
def test_valid_fixtures_validate_clean(name):
    errors, _warnings = validate_file(FIXTURES / name)
    assert errors == [], "\n".join(str(e) for e in errors)


def test_hatch_with_reason_warns_but_passes():
    errors, warnings = validate_file(FIXTURES / "hatch.rrl")
    assert errors == []
    assert len(warnings) == 1
    assert "escape hatch" in warnings[0]


@pytest.mark.parametrize("name,message", NEGATIVE.items())
def test_negative_fixtures_fail_with_their_message(name, message):
    errors, _warnings = validate_file(BAD / name)
    assert errors, f"{name} should not validate"
    assert any(message in str(e) for e in errors), "\n".join(str(e) for e in errors)


def test_error_format_has_file_line_caret_and_fix():
    errors, _ = validate_file(BAD / "mixed_units.rrl")
    rendered = str(errors[0])
    assert rendered.startswith("mixed_units.rrl:7 — can't add score to cents")
    assert "^" in rendered
    assert "Fix: convert money to a share first" in rendered


def test_funding_fixture_parses_to_the_locked_rule():
    parsed = parse((FIXTURES / "funding.rrl").read_text(), "funding.rrl")
    assert parsed.version == 1
    assert parsed.applies_to == 119
    block = parsed.blocks[0]
    assert (block.kind, block.name) == ("publish", "funding")
    assert [a.name for a in block.assigns] == ["dirty_money", "money_raised", "dirty_share", "score"]
    outcomes = {(w.kind, w.reason) for w in block.whens}
    assert ("absent", None) in outcomes
    assert ("score", "udp_only") in outcomes
    assert ("null", "no_countable_money") in outcomes
    assert [e.name for e in block.examples] == ["udp_only", "no_countable_money"]
    assert block.explain_placeholders == ["dirty_share", "money_raised"]


def test_total_block_parses_to_the_window_aggregate():
    parsed = parse((FIXTURES / "funding.rrl").read_text(), "funding.rrl")
    total = parsed.blocks[0].assigns[1]
    assert total.name == "money_raised"
    assert total.expr.name == "window_total"
    assert total.expr.args[0].parts == ("campaign_summaries",)
    assert total.expr.kwargs["over"].parts == ("mark", "window")
    assert [i.parts[0] for i in total.expr.kwargs["parts"].items] == [
        "individual",
        "committee",
        "party",
    ]
    assert [i.parts[0] for i in total.expr.kwargs["exclude"].items] == [
        "own_money",
        "loans",
        "transfers",
    ]


def test_ruleset_validates_clean(tmp_path):
    for name in VALID:
        if name == "hatch.rrl":
            continue
        (tmp_path / name).write_text((FIXTURES / name).read_text())
    errors, _warnings = validate_ruleset(tmp_path)
    assert errors == [], "\n".join(str(e) for e in errors)


def test_ruleset_roster_entry_without_a_file_fails(tmp_path):
    for name in ("funding.rrl", "votes.rrl", "verdict.rrl", "promises.rrl"):
        (tmp_path / name).write_text((FIXTURES / name).read_text())
    errors, _ = validate_ruleset(tmp_path)
    assert any("roster names conduct" in str(e) for e in errors)


def test_ruleset_factor_off_the_roster_fails(tmp_path):
    for name in ("funding.rrl", "votes.rrl", "verdict.rrl", "promises.rrl", "conduct.rrl"):
        (tmp_path / name).write_text((FIXTURES / name).read_text())
    (tmp_path / "stink.rrl").write_text(
        (FIXTURES / "conduct.rrl").read_text().replace("conduct", "stink")
    )
    errors, _ = validate_ruleset(tmp_path)
    assert any("factor stink is not on the roster" in str(e) for e in errors)


def test_registry_from_manifest_excludes_staging(tmp_path):
    manifest = {
        "nodes": {
            "model.receipts.marks": {
                "resource_type": "model",
                "name": "marks",
                "original_file_path": "models/rules/marks.sql",
                "columns": {"udp_for": {}},
            },
            "model.receipts.stg_fec": {
                "resource_type": "model",
                "name": "stg_fec",
                "original_file_path": "models/staging/stg_fec.sql",
                "columns": {"amount": {}},
            },
            "seed.receipts.x": {
                "resource_type": "seed",
                "name": "x",
                "original_file_path": "seeds/x.csv",
                "columns": {},
            },
        }
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    registry = from_manifest(path, {"marks": {"udp_for": "cents"}})
    assert registry.unit_of("marks", "udp_for") == "cents"
    assert not registry.has_model("stg_fec")


def test_staging_input_is_not_a_sealed_input():
    source = (FIXTURES / "funding.rrl").read_text().replace("marks.udp_for", "stg_fec.amount")
    errors, _ = validate_source(source, "funding.rrl")
    assert any("unknown field stg_fec.amount" in str(e) for e in errors)


def test_cli_check_exit_codes(capsys):
    assert cli_main(["check", str(FIXTURES / "funding.rrl")]) == 0
    assert cli_main(["check", str(BAD / "mixed_units.rrl")]) == 1
    out = capsys.readouterr().out
    assert "can't add score to cents" in out
