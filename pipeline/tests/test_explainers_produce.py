"""The producer: swipe rows in, generate's records out, treatments labeled."""

import json
from pathlib import Path

from explainers import generate, produce

ROWS = [
    {
        "card_kind": "bill",
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": None,
        "summary_text": "This Act provides $70 billion for border security.",
    },
    {
        "card_kind": "bill",
        "bill_key": "119-hr-1",
        "title": "One Big Beautiful Bill Act",
        "short_title": None,
        "summary_text": "x" * (produce.MASSIVE_SUMMARY_CHARS + 1),
    },
    {
        "card_kind": "bill",
        "bill_key": "119-hr-9000",
        "title": "Consolidated Appropriations Act, 2026",
        "short_title": None,
        "summary_text": "A short summary of a package.",
    },
    {
        "card_kind": "bill",
        "bill_key": "119-hjres-72",
        "title": "Terminating the national emergency",
        "short_title": None,
        "summary_text": None,
    },
    {
        "card_kind": "amendment",
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": None,
        "summary_text": "This Act provides $70 billion for border security.",
    },
]


def test_treatments_follow_the_design_note():
    records, notes = produce.assemble(ROWS)
    by_key = {record["bill_key"]: record["treatment"] for record in records}
    assert by_key == {
        "119-s-2": "normal",
        "119-hr-1": "massive",
        "119-hr-9000": "massive",
        "119-hjres-72": "fallback",
    }
    # The amendment card names the same bill as the first row and is not
    # produced twice; the three skips are each said out loud.
    assert len(records) == 4
    assert len(notes) == 3
    assert any("119-hr-1" in note and "characters" in note for note in notes)
    assert any("119-hr-9000" in note and "consolidated appropriations" in note for note in notes)
    assert any("119-hjres-72" in note and "no CRS summary" in note for note in notes)


def test_records_feed_generate_and_normal_and_massive_are_planned(tmp_path: Path):
    records, _ = produce.assemble(ROWS)
    path = tmp_path / "bills.json"
    path.write_text(json.dumps(records))
    todo, notes = generate.plan(generate.read_bills(path), {})
    assert [bill.bill_key for bill in todo] == ["119-s-2", "119-hr-1", "119-hr-9000"]
    assert len(notes) == 1


def fallback_row(**overrides) -> dict:
    row = {
        "card_kind": "bill",
        "bill_key": "119-hjres-72",
        "title": "Terminating the national emergency",
        "short_title": None,
        "summary_text": None,
    }
    return {**row, **overrides}


def test_a_fallback_record_carries_its_own_text_first_then_the_acted_on_document():
    records, notes = produce.assemble(
        [fallback_row(bill_text="The bill's own words.", acted_on_text="The document's words.")]
    )
    assert records[0]["source_text"] == "The bill's own words."
    assert records[0]["source_label"] == "bill text"
    assert notes == []

    records, notes = produce.assemble([fallback_row(acted_on_text="The document's words.")])
    assert records[0]["source_text"] == "The document's words."
    assert records[0]["source_label"] == "document it acts on"
    assert notes == []


def test_a_fallback_record_with_no_text_in_the_data_is_written_and_said():
    records, notes = produce.assemble([fallback_row()])
    assert records[0]["treatment"] == "fallback"
    assert records[0]["source_text"] == ""
    assert len(notes) == 1 and "no fallback text" in notes[0]
