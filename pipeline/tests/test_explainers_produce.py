"""The producer: swipe rows in, generate's records out, treatments labeled."""

import json
from pathlib import Path

import pytest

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


def test_a_no_summary_bill_with_a_fetched_text_produces_a_fallback_record(tmp_path: Path):
    """End to end through the producer's own query: the build's bill texts join the swipe rows,
    and a no-summary bill's record comes out carrying its text under the bill-text label, ready
    for generate's plan."""
    duckdb = pytest.importorskip("duckdb")
    database = tmp_path / "receipts.duckdb"
    connection = duckdb.connect(str(database))
    connection.execute(
        "create table swipe_bills (card_kind varchar, bill_key varchar, rank integer,"
        " roll_calls struct(chamber varchar, congress integer, session integer, roll_number integer)[])"
    )
    connection.execute(
        "create table roll_calls (chamber varchar, congress integer, session integer,"
        " roll_number integer, amendment_key varchar, bill_key varchar)"
    )
    connection.execute(
        "create table amendments (amendment_key varchar, chamber varchar, description varchar,"
        " billstatus_purpose varchar, billstatus_number varchar)"
    )
    connection.execute(
        "create table bill_details (bill_key varchar, congress integer, bill_type varchar,"
        " bill_number integer, title varchar, short_title varchar, summary_text varchar)"
    )
    connection.execute(
        "create table stg_govinfo__bill_texts (congress integer, bill_type varchar,"
        " bill_number integer, text_version varchar, text_stage varchar, bill_text varchar,"
        " source_url varchar)"
    )
    connection.execute("insert into swipe_bills values ('bill', '119-hjres-72', 1, null)")
    connection.execute(
        "insert into bill_details values ('119-hjres-72', 119, 'hjres', 72,"
        " 'Terminating the national emergency', null, null)"
    )
    connection.execute(
        "insert into stg_govinfo__bill_texts values (119, 'hjres', 72, 'eh',"
        " 'Engrossed-in-House', 'That the national emergency is hereby terminated.', 'x')"
    )
    connection.close()

    out = tmp_path / "bills.json"
    assert produce.main([str(database), "--out", str(out)]) == 0
    records = json.loads(out.read_text())
    assert len(records) == 1
    assert records[0]["treatment"] == "fallback"
    assert records[0]["source_text"] == "That the national emergency is hereby terminated."
    assert records[0]["source_label"] == "bill text"

    todo, notes = generate.plan(generate.read_bills(out), {})
    assert [bill.bill_key for bill in todo] == ["119-hjres-72"]
    assert notes == []


def amendment_row(**overrides) -> dict:
    row = {
        "bill_key": "119-s-9999",
        "title": "Placeholder Act of 2026",
        "short_title": None,
        "amendment_key": "119-s-9998",
        "amendment_chamber": "S",
        "description": None,
        "billstatus_purpose": "To make a placeholder change to the placeholder program.",
        "billstatus_number": "9998",
    }
    return {**row, **overrides}


def test_a_matched_senate_amendment_records_its_billstatus_purpose_under_its_label():
    records, notes = produce.assemble_amendments([amendment_row()])
    assert notes == []
    assert records == [
        {
            "amendment_key": "119-s-9998",
            "bill_key": "119-s-9999",
            "title": "Placeholder Act of 2026",
            "short_title": None,
            "summary_text": "",
            "treatment": "amendment",
            "designation": "S.Amdt. 9998",
            "source_text": "To make a placeholder change to the placeholder program.",
            "source_label": "the amendment's official purpose",
        }
    ]


def test_a_matched_house_amendment_records_its_description_and_govinfos_number():
    # The Clerk's number for this amendment is 3; GovInfo numbers the item
    # H.Amdt. 25. The record names the item the rendering is made from, so the
    # designation is GovInfo's number, never the Clerk's.
    records, notes = produce.assemble_amendments(
        [
            amendment_row(
                bill_key="119-hr-2483",
                amendment_key="119-h-3",
                amendment_chamber="H",
                description="An amendment to do a placeholder thing in the bill.",
                billstatus_purpose=None,
                billstatus_number="25",
            )
        ]
    )
    assert notes == []
    assert records[0]["designation"] == "H.Amdt. 25"
    assert records[0]["source_text"] == "An amendment to do a placeholder thing in the bill."
    assert records[0]["source_label"] == "the amendment's official description"


def test_an_unmatched_amendment_gets_no_record_and_the_skip_is_said():
    records, notes = produce.assemble_amendments(
        [amendment_row(description=None, billstatus_purpose=None, billstatus_number=None)]
    )
    assert records == []
    assert len(notes) == 1 and "no Bill Status item claims its recorded vote" in notes[0]

    records, notes = produce.assemble_amendments([amendment_row(amendment_key=None)])
    assert records == []
    assert len(notes) == 1 and "names no amendment in the data" in notes[0]


def test_a_matched_item_with_no_text_gets_no_record_and_the_skip_is_said():
    records, notes = produce.assemble_amendments(
        [amendment_row(description=None, billstatus_purpose=None)]
    )
    assert records == []
    assert len(notes) == 1 and "carries no description or purpose" in notes[0]
