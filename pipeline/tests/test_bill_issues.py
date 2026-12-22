"""Which issue dial each bill answers to: the model runs on a small table of placeholder bills."""

import re
from pathlib import Path

import duckdb
import pytest

MODEL = Path(__file__).parents[2] / "rules" / "models" / "votes" / "bill_issues.sql"


def issue(area: str | None, title: str = "Placeholder Act", short: str | None = None, summary: str | None = None) -> str | None:
    con = duckdb.connect()
    con.execute(
        "create table bill_details (bill_key varchar, policy_area varchar, title varchar, short_title varchar,"
        " summary_first_sentence varchar)"
    )
    con.execute("insert into bill_details values ('119-hr-1', ?, ?, ?, ?)", [area, title, short, summary])
    sql = re.sub(r"\{\{\s*ref\('(\w+)'\)\s*\}\}", r"\1", MODEL.read_text())
    [(found,)] = con.execute(f"select issue from ({sql})").fetchall()
    return found


@pytest.mark.parametrize(
    ("area", "expected"),
    [("Health", "health"), ("Immigration", "immigration"), ("Taxation", "economy"), ("Congress", "democracy"),
     ("Civil Rights and Liberties, Minority Issues", "democracy"), ("Environmental Protection", None), (None, None)],
)
def test_a_bill_goes_by_its_policy_area(area, expected):
    assert issue(area) == expected


def test_a_gun_word_in_the_titles_or_the_summary_opening_wins_over_the_policy_area():
    assert issue("Crime and Law Enforcement", summary="This bill lets officers carry concealed FIREARMS.") == "guns"
    assert issue("Health", title="Veterans 2nd Amendment Protection Act") == "guns"
    assert issue(None, short="Gun Placeholder Act") == "guns"


def test_only_whole_words_count():
    assert issue("Health", summary="Work has begun on burgundy placeholders.") == "health"
