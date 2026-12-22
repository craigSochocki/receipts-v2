"""Bill texts in the build: stg_govinfo__bill_texts, from the fixture world's two printings of
placeholder S. 9999 — the introduced printing and the engrossed one, of which the engrossed stands."""

import pytest
from dbt_runner import query

pytestmark = pytest.mark.dbt


def test_one_row_per_bill_carrying_the_newest_printings_words(built):
    rows = query(
        built,
        "select congress, bill_type, bill_number, text_version, bill_text, source_url"
        " from stg_govinfo__bill_texts",
    )
    assert len(rows) == 1
    congress, bill_type, bill_number, version, text, url = rows[0]
    assert (congress, bill_type, bill_number, version) == (119, "s", 9999, "es")
    assert "As passed, this Act makes a placeholder change" in text
    assert "As introduced" not in text
    assert url.endswith("/BILLS/119/1/s/BILLS-119s9999es.xml")
