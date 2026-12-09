import sqlite3
from pathlib import Path

from model.d1 import D1_TABLES, columns, schema_sql, views_json

SCHEMA = Path(__file__).parents[1] / "d1" / "schema.sql"
VIEWS = Path(__file__).parents[2] / "site" / "functions" / "api" / "views.json"


def test_committed_schema_matches_the_classes():
    assert SCHEMA.read_text() == schema_sql()


def test_every_money_column_is_an_integer():
    for table in D1_TABLES.values():
        for column in columns(table.row):
            if column.name.endswith("_cents"):
                assert column.sql_type == "INTEGER", column.name


def test_single_individual_gifts_stay_out():
    assert D1_TABLES["contributions"].where == "donor_kind <> 'individual'"
    assert "employer_gifts" in D1_TABLES


def test_the_schema_runs_twice_on_sqlite():
    connection = sqlite3.connect(":memory:")
    connection.executescript(schema_sql())
    connection.executescript(schema_sql())
    views = {name for (name,) in connection.execute("select name from sqlite_master where type = 'view'")}
    assert views == {f"ask_{name}" for name in D1_TABLES} | {"shown_load"}


def test_a_view_shows_only_rows_valid_at_the_finished_load():
    connection = sqlite3.connect(":memory:")
    connection.executescript(schema_sql())
    insert = (
        "insert into donor_blocs (donor_committee_id, bloc, rule, row_hash, valid_from, valid_to)"
        " values (?, 'aipac', 'placeholder rule', ?, ?, ?)"
    )
    connection.execute(insert, ("C1", "a", 1, 2))  # replaced by load 2
    connection.execute(insert, ("C2", "b", 1, None))  # unchanged
    connection.execute(insert, ("C3", "c", 2, None))  # added by load 2
    connection.execute("insert into loaded values ('donor_blocs', 'x', 1, 2)")

    def shown() -> set[str]:
        return {row[0] for row in connection.execute("select donor_committee_id from ask_donor_blocs")}

    assert shown() == {"C1", "C2"}
    connection.execute("update loaded set current_load = 2, pending_load = null")
    assert shown() == {"C2", "C3"}


def test_every_view_waits_for_the_last_table_to_finish_a_load():
    connection = sqlite3.connect(":memory:")
    connection.executescript(schema_sql())
    insert = (
        "insert into donor_blocs (donor_committee_id, bloc, rule, row_hash, valid_from, valid_to)"
        " values (?, 'aipac', 'placeholder rule', ?, ?, ?)"
    )
    connection.execute(insert, ("C1", "a", 1, 2))
    connection.execute(insert, ("C2", "b", 2, None))
    connection.execute("insert into loaded values ('donor_blocs', 'x', 2, null)")
    connection.execute("insert into loaded values ('seats', 'y', 1, 2)")

    def shown() -> set[str]:
        return {row[0] for row in connection.execute("select donor_committee_id from ask_donor_blocs")}

    assert shown() == {"C1"}
    connection.execute("update loaded set current_load = 2, pending_load = null where table_name = 'seats'")
    assert shown() == {"C2"}


def test_committed_views_list_matches_the_classes():
    assert VIEWS.read_text() == views_json()


def test_votes_is_published_but_not_loaded_into_d1_and_the_bill_tables_are_loaded():
    from model.published import PUBLISHED

    assert {"roll_calls", "votes", "bills", "bill_details"} <= set(PUBLISHED)
    assert "votes" not in D1_TABLES
    assert {"roll_calls", "bills", "bill_details"} <= set(D1_TABLES)
