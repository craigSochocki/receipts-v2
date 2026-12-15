"""Statements read from saved campaign pages. Fixture data is placeholder."""

from pathlib import Path

from statements.page_text import blocks, read_saved, statement_id

RAW = Path(__file__).parent / "fixtures" / "raw"


def test_blocks_keep_the_pages_own_words_and_skip_menus_footers_scripts_and_short_bits():
    html = b"""<html><head><script>var x = "a script that is long enough to count as words";</script></head><body>
    <nav><li>A menu item that is long enough to count as a statement</li></nav>
    <h2>Lowering costs for working families here</h2>
    <p>I will   vote for<br>the Placeholder Act, &amp; nothing less.</p>
    <ul><li>Too short to count</li></ul>
    <footer><p>Paid for by Placeholder for Congress, a placeholder committee.</p></footer>
    </body></html>"""
    assert blocks(html) == [
        "Lowering costs for working families here",
        "I will vote for the Placeholder Act, & nothing less.",
    ]


def test_a_list_item_holding_a_paragraph_keeps_both_parts_apart():
    html = b"<ul><li>Lead words before the paragraph that count <p>The paragraph inside the list item counts too.</p></li></ul>"
    assert blocks(html) == ["Lead words before the paragraph that count", "The paragraph inside the list item counts too."]


def test_the_same_words_keep_one_id_per_candidate():
    assert statement_id("H6XX01001", "words") == statement_id("H6XX01001", "words")
    assert statement_id("H6XX01001", "words") != statement_id("S0XX00011", "words")


def test_saved_pages_read_as_statements_in_page_order_and_a_short_heading_is_left_out():
    statements = list(read_saved(RAW))
    assert [(s.block_number, s.exact_text) for s in statements] == [
        (1, "I will vote for the Placeholder Act, H.R. 0000, on the first day."),
        (2, "Lower placeholder costs for every family in the district."),
        (3, "I will always protect placeholder benefits for every senior."),
    ]
    assert {s.page_url for s in statements} == {"https://www.placeholder-campaign.example/"}
