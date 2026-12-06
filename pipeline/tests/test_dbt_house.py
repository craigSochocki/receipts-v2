import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_house_committees_are_principal_and_authorized_only(built):
    rows = set(query(built, "select candidate_id, committee_id, designation from house_committees"))
    assert rows == {
        ("H6XX01001", "C90000001", "P"),
        ("H6XX01001", "C90000002", "A"),
        ("H6XX02002", "C90000003", "P"),
        ("H6XX03003", "C90000004", "P"),
    }


def test_joint_and_senate_committees_are_out(built):
    committees = {r[0] for r in query(built, "select distinct committee_id from house_contributions")}
    assert "C90000009" not in committees and "C90000005" not in committees


def test_two_committees_one_candidate(built):
    [(n,)] = query(
        built,
        "select count(distinct committee_id) from house_contributions"
        " where candidate_id = 'H6XX01001' and donor_kind = 'individual'",
    )
    assert n == 2


def test_committee_rows_name_the_giving_committee(built):
    rows = set(
        query(
            built,
            "select donor_committee_id, committee_id, candidate_id, amount_cents, contributor_name"
            " from house_contributions where donor_kind = 'committee'",
        )
    )
    assert rows == {
        ("C00797670", "C90000001", "H6XX01001", 500000, "PLACEHOLDER TRACKED PAC"),
        ("C90000101", "C90000001", "H6XX01001", 100000, "PLACEHOLDER CORPORATION PAC"),
        ("C90000101", "C90000004", "H6XX03003", 200000, "PLACEHOLDER CORPORATION PAC"),
    }


def test_every_row_keeps_its_source(built):
    rows = query(built, "select source_file, count(*) from house_contributions group by 1 order by 1")
    assert rows == [("indiv", 4), ("pas2", 3)]


def test_published_tables_are_written_as_parquet(built):
    assert (built / "published" / "house_contributions.parquet").exists()


def test_duplicate_source_id_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    first_row = indiv.read_text().splitlines()[0]
    with indiv.open("a") as file:
        file.write(first_row + "\n")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "unique_house_contributions_source_id" in result.stdout
