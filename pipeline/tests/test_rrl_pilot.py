"""The production ruleset in rules/rrl/, the source of truth for the
verdict (RRL.md, cutover of Dec 23, 2026): the artifacts generated
from it, spliced into the shared files, and the golden diff.

The golden diff computes the funding score two independent ways over
the same built data: the model the compiler generated from
rules/rrl/funding.rrl, and a hand computation written here from the
locked definition (VERDICT.md and RRL.md) over clean_marks and
window_totals. Score, reason and row presence must match exactly,
member by member, mark by mark. The rule is authoritative; the hand
computation is an independent check on the compiler, so a change to
the funding rule changes both.
"""

import dataclasses
import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from dbt_runner import query

from model.d1 import D1Table, create_table, create_view, views_json
from model.published import PUBLISHED, MemberFunding, MemberScoredProceduralVotes
from rrl import generate_artifacts_for_files, generate_file, parse, validate_ruleset
from rrl.artifacts import ask_samples_entry

ROOT = Path(__file__).parents[2]
RULES_RRL = ROOT / "rules" / "rrl"
RULESET = [
    RULES_RRL / name
    for name in ("funding.rrl", "votes.rrl", "verdict.rrl", "promises.rrl", "conduct.rrl")
]
FACTORS = ROOT / "rules" / "models" / "factors"
GENERATED_TESTS = ROOT / "rules" / "rrl" / "generated"
SCHEMA = ROOT / "pipeline" / "d1" / "schema.sql"
VIEWS = ROOT / "site" / "functions" / "api" / "views.json"
ASK_SAMPLES = ROOT / "pipeline" / "dbt" / "models" / "screens" / "ask_samples.sql"


def test_the_production_ruleset_validates():
    errors, warnings = validate_ruleset(RULES_RRL)
    assert errors == [], "\n".join(str(e) for e in errors)
    assert warnings == []


def test_the_tier_map_names_every_published_roll_call_kind():
    # A kind the map misspells or leaves out would fall to the _ default and
    # weigh nothing. The kinds are the ones roll_call_kinds declares; only
    # "other" is meant to reach the default.
    models = yaml.safe_load((ROOT / "rules" / "models" / "votes" / "_votes.yml").read_text())
    columns = next(m for m in models["models"] if m["name"] == "roll_call_kinds")["columns"]
    column = next(c for c in columns if c["name"] == "roll_call_kind")
    declared = next(t["accepted_values"] for t in column["data_tests"] if "accepted_values" in t)
    kinds = set(declared["arguments"]["values"])
    tiers = parse((RULES_RRL / "votes.rrl").read_text(), "votes.rrl").maps[0]
    assert {entry.key for entry in tiers.entries} - {"_"} == kinds - {"other"}


MODELS = {"funding.rrl": "funding", "votes.rrl": "scored_procedural_votes"}


@pytest.mark.parametrize("rules, model", MODELS.items())
def test_the_generated_model_and_tests_match_the_checked_in_files(rules, model):
    errors, _warnings, outputs = generate_file(RULES_RRL / rules)
    assert errors == [], "\n".join(str(e) for e in errors)
    assert outputs[f"{model}.sql"] == (FACTORS / f"{model}.sql").read_text()
    name = f"test_{model}_generated.py"
    assert outputs[name] == (GENERATED_TESTS / name).read_text()


@pytest.mark.parametrize("model", MODELS.values())
def test_the_generated_tests_pass_on_the_production_model(model):
    # The generated test file sits beside the rules, not beside the
    # model: dbt reads every .py under models/ as a Python model.
    # Its MODEL constant is pointed at the production model here.
    name = f"test_{model}_generated"
    spec = importlib.util.spec_from_file_location(name, GENERATED_TESTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.MODEL = FACTORS / f"{model}.sql"
    tests = [getattr(module, name) for name in dir(module) if name.startswith("test_")]
    assert tests
    for test in tests:
        test()


def _artifacts():
    errors, _warnings, outputs = generate_artifacts_for_files(RULESET)
    assert errors == [], "\n".join(str(e) for e in errors)
    return outputs


def test_the_verdict_spec_the_site_reads_is_the_generated_one():
    spec = ROOT / "site" / "src" / "lib" / "verdict-spec.generated.json"
    assert spec.read_text() == _artifacts()["verdict_spec.json"]


# Each published table the rules generate: its rules file, its artifacts' name and its row.
TABLES = {
    "member_funding": ("funding.rrl", "funding", MemberFunding),
    "member_scored_procedural_votes": (
        "votes.rrl", "scored_procedural_votes", MemberScoredProceduralVotes,
    ),
}
each_table = pytest.mark.parametrize("table", TABLES)


@each_table
def test_the_published_registration_is_the_generated_one(table, tmp_path):
    _rules, name, row = TABLES[table]
    fragment = tmp_path / f"{name}_published.py"
    fragment.write_text(_artifacts()[f"{name}.published.py"])
    spec = importlib.util.spec_from_file_location(f"{name}_published", fragment)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    generated = module.PUBLISHED[table]
    assert PUBLISHED[table] is row
    assert [(f.name, f.type) for f in dataclasses.fields(generated)] == [
        (f.name, f.type) for f in dataclasses.fields(row)
    ]
    assert generated.__doc__ == row.__doc__


@each_table
def test_the_d1_entry_is_the_generated_one(table):
    _rules, name, row = TABLES[table]
    expected = create_table(table, row) + "\n\n" + create_view(table, row) + "\n"
    assert _artifacts()[f"{name}.d1.sql"] == expected
    assert expected in SCHEMA.read_text()


@each_table
def test_the_views_entry_is_the_generated_one(table):
    _rules, name, row = TABLES[table]
    generated = _artifacts()[f"{name}.views.json"]
    view = f"ask_{table}"
    assert json.loads(VIEWS.read_text())[view] == json.loads(generated)[view]
    assert generated == views_json({table: D1Table(row)})


@each_table
def test_the_ask_samples_entry_is_spliced(table):
    rules, _name, _row = TABLES[table]
    block = parse((RULES_RRL / rules).read_text(), rules).blocks[0]
    assert ASK_SAMPLES.read_text().count(ask_samples_entry(block)) == 1


# The locked funding definition, computed by hand from the two
# hand-built inputs: dirty money is what the marks record the member
# kept from corporate PACs and AIPAC plus UDP spending for them;
# money raised is the window total beside the same mark.
REFERENCE = """
with inputs as (
    select
        m.congress,
        m.candidate_id,
        m.mark_kind,
        m.corporate_pac_kept_cents + m.aipac_kept_cents + m.udp_for_cents as dirty_money,
        w.total_raised_cents as money_raised
    from clean_marks as m
    join window_totals as w using (congress, candidate_id, mark_kind)
    where m.mark <> 'no_money'
)
select
    congress,
    candidate_id,
    mark_kind,
    case
        when dirty_money > 0 and money_raised = 0 then 0.0
        when dirty_money = 0 and money_raised = 0 then null
        else round(100.0 * (1 - least(greatest(dirty_money * 1.0 / nullif(money_raised, 0), 0), 1)), 1)
    end as score,
    case
        when dirty_money > 0 and money_raised = 0 then 'udp_only'
        when dirty_money = 0 and money_raised = 0 then 'no_countable_money'
    end as reason
from inputs
"""


def _rows(world, sql: str) -> set:
    return {
        (
            congress,
            candidate_id,
            mark_kind,
            None if score is None else round(float(score), 1),
            reason,
        )
        for congress, candidate_id, mark_kind, score, reason in query(world, sql)
    }


@pytest.mark.dbt
def test_golden_diff_the_generated_model_matches_the_hand_computation(built):
    generated = _rows(built, "select congress, candidate_id, mark_kind, score, reason from funding")
    reference = _rows(built, REFERENCE)
    assert generated, "the generated model scored nobody"
    assert reference, "the hand computation scored nobody"
    assert generated == reference


@pytest.mark.dbt
def test_golden_diff_the_published_table_matches_the_generated_model(built):
    published = _rows(
        built, "select congress, candidate_id, mark_kind, score, reason from member_funding"
    )
    generated = _rows(built, "select congress, candidate_id, mark_kind, score, reason from funding")
    assert published == generated


@pytest.mark.dbt
def test_no_money_marks_have_no_funding_row(built):
    assert query(
        built,
        "select count(*) from funding as f"
        " join clean_marks as m using (congress, candidate_id, mark_kind)"
        " where m.mark = 'no_money'",
    ) == [(0,)]
    scored = query(built, "select count(*) from clean_marks where mark <> 'no_money'")
    assert query(built, "select count(*) from funding") == scored


# The marks test world (test_dbt_clean_marks) gives a dozen members
# one kind of money each — refunds, earmarks, party spending, old
# gifts — over two Congresses. Its summaries cover only some of
# them, so all three funding states occur: plain scores, 0 with
# udp_only, and null with no_countable_money.
from test_dbt_clean_marks import clean_world  # noqa: F401


@pytest.mark.dbt
def test_golden_diff_on_the_marks_world(clean_world):  # noqa: F811
    generated = _rows(
        clean_world, "select congress, candidate_id, mark_kind, score, reason from funding"
    )
    reference = _rows(clean_world, REFERENCE)
    reasons = {row[4] for row in generated}
    assert {None, "udp_only", "no_countable_money"} <= reasons
    assert generated == reference
