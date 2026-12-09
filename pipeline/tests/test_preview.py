from publish.preview import LONGEST_VALUE, shown, table_markdown


def test_a_table_is_shown_with_its_count_columns_and_rows():
    text = table_markdown("bills", 1234, [("bill_key", "VARCHAR"), ("title", "VARCHAR")], [("119-hr-1", "A | B"), ("119-s-2", None)])
    assert "### bills" in text
    assert "1,234 rows. Columns: bill_key VARCHAR, title VARCHAR" in text
    assert "| 119-hr-1 | A / B |" in text
    assert "| 119-s-2 |  |" in text


def test_a_long_value_is_cut_and_a_newline_flattened():
    assert len(shown("x" * 200)) == LONGEST_VALUE
    assert shown("a\nb") == "a b"
