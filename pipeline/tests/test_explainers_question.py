"""The card's question and note: the prompt, the gates, and the one-time ask of cached bills."""

import json
from datetime import date
from pathlib import Path

import pytest

from explainers import batch, generate, question, queue
from explainers.prompt import Bill
from explainers.publish_screen import EDITS, build_screen

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
SOURCE = (FIXTURES / "s2_source.txt").read_text()
ANSWER = json.loads((FIXTURES / "s2_rendering.json").read_text())
HASH = generate.source_hash(SOURCE)
TODAY = date(2026, 12, 23)
OLD = {
    "plain_english": "Words Craig approved.",
    "if_it_passes": "If it passes: they stay.",
    "short_line": "Approved words.",
    "source": "CRS summary",
    "source_hash": HASH,
}


def s2(**overrides) -> Bill:
    values = {
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": "Secure America Act",
        "source_text": SOURCE,
    }
    return Bill(**{**values, **overrides})


def said(**overrides) -> batch.Answer:
    return batch.Answer(json.dumps({**ANSWER, **overrides}), None, 0, 0)


@pytest.mark.parametrize("name", ["s2", "hr1", "hjres72", "hjres130"])
def test_a_good_question_passes(name: str) -> None:
    rendering = json.loads((FIXTURES / f"{name}_rendering.json").read_text())
    assert question.check_question(rendering, (FIXTURES / f"{name}_source.txt").read_text()) == []


@pytest.mark.parametrize(
    ("changed", "why"),
    [
        ({"question": "Should Congress spend more on the border?"}, "plain verb"),
        ({"question": "Spend more on the border."}, "question mark"),
        ({"question": "Spend more? Hire more?"}, "one sentence"),
        ({"question": "Spend " + "more " * 18 + "?"}, "at most 18 words"),
        ({"question": "Spend $71 billion on the border?"}, "number not in the source"),
        ({"question": "Raise appropriations for the border?"}, "banned jargon"),
        ({"question": None}, "non-empty"),
        ({"note": ""}, "non-empty"),
        ({"note": "One. Two. Three."}, "1-2 sentences"),
        ({"note": "Is it worth it?"}, "must not ask"),
    ],
)
def test_a_question_that_breaks_a_rule_is_held_with_its_rendering(changed: dict, why: str) -> None:
    published, held, _ = generate.route(s2(), said(**changed), TODAY)
    assert published is None and held is not None
    assert why in held.row["reasoning"]


def test_an_answer_from_before_the_question_still_publishes() -> None:
    before = {key: value for key, value in ANSWER.items() if key not in question.FIELDS}
    published, held, _ = generate.route(s2(), batch.Answer(json.dumps(before), None, 0, 0), TODAY)
    assert held is None and published is not None and "question" not in published


def test_a_cached_bill_is_asked_once_and_keeps_its_own_words() -> None:
    cache = {"119-s-2": {"source_hash": HASH, "rendering": OLD}}
    todo, notes = generate.plan([s2()], cache)
    assert todo == [s2()] and any("no question" in note for note in notes)
    published, held, _ = generate.backfill(s2(), said(), OLD, TODAY)
    assert held is None
    assert published == {**OLD, "question": ANSWER["question"], "note": ANSWER["note"]}
    cache["119-s-2"]["rendering"] = published
    assert generate.plan([s2()], cache)[0] == []


def test_a_failed_ask_leaves_the_cached_words_standing() -> None:
    published, held, _ = generate.backfill(s2(), said(question="Should it?"), OLD, TODAY)
    assert published is None and held is not None
    error = batch.Answer(None, "expired", 0, 0)
    published, held, note = generate.backfill(s2(), error, OLD, TODAY)
    assert published is None and held is None and note is not None and "stands" in note


def test_cached_bills_wait_when_the_month_cannot_cover_them(tmp_path: Path) -> None:
    keys = [f"119-s-{number}" for number in range(2, 8)]
    records = [
        {"bill_key": key, "title": "An Act", "short_title": "An Act", "summary_text": SOURCE}
        for key in keys
    ]
    (tmp_path / "bills.json").write_text(json.dumps(records))
    out = tmp_path / "out"
    out.mkdir()
    # All but the last bill are cached; the last is new and must go whatever else waits.
    cache = {key: {"source_hash": HASH, "rendering": OLD} for key in keys[:-1]}
    (out / "cache.json").write_text(json.dumps(cache))
    month = date.today().strftime("%Y-%m")
    left = 150_000
    ledger = {"months": {month: generate.CAP_MICRODOLLARS - left}}
    (out / "ledger.json").write_text(json.dumps(ledger))
    assert generate.main([str(tmp_path / "bills.json"), "--out", str(out)]) == 0
    manifest = json.loads((out / "manifest.json").read_text())
    assert "119-s-7" in manifest["to_generate"]
    assert 1 < len(manifest["to_generate"]) < len(keys)
    assert manifest["estimated_cost_microdollars"] <= left
    assert any("wait for a later batch" in note for note in manifest["notes"])


def test_amendments_are_not_asked() -> None:
    bill = s2(bill_key="amdt-119-s-1", amendment_key="119-s-1", parent_bill_key="119-s-2")
    assert generate.missing_fields(bill, OLD) == []


def test_an_approved_rendering_keeps_its_question_through_the_queue() -> None:
    item = {"kind": "held", "item_id": "i", "source_hash": HASH, "rendering": json.dumps(ANSWER)}
    held = [{"item_id": "i", "source_label": "CRS summary"}]
    rendering = queue._rendering(item, held)
    assert rendering is not None and rendering["question"] == ANSWER["question"]
    half = {**item, "rendering": json.dumps({**ANSWER, "note": None})}
    assert queue._rendering(half, held) is None


def test_a_hand_written_question_covers_the_generated_one_for_its_source_only() -> None:
    record = {"bill_key": "119-s-2", "title": "An Act", "short_title": None, "summary_text": SOURCE}
    words = {**OLD, "question": "Generated?", "note": "Generated."}
    cache = {"119-s-2": {"source_hash": HASH, "rendering": words}}
    edit = {"question": "Written?", "note": "Written.", "why": "vague", "source_hash": HASH}
    entry = build_screen([record], cache, [], {"119-s-2": edit})["entries"]["119-s-2"]
    assert entry == {"status": "published", **words, "question": "Written?", "note": "Written."}
    assert cache["119-s-2"]["rendering"] == words
    stale = {**edit, "source_hash": "older"}
    entry = build_screen([record], cache, [], {"119-s-2": stale})["entries"]["119-s-2"]
    assert entry["question"] == "Generated?"


def test_every_hand_written_question_keeps_the_card_rules() -> None:
    for bill_key, row in json.loads(EDITS.read_text()).items():
        # The words stand in as their own source: only shape and language are checked here.
        assert question.check_question(row, f"{row['question']} {row['note']}") == [], bill_key
        assert row["why"] and len(row["source_hash"]) == 64
