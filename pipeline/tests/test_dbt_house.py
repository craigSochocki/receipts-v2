import pytest
from dbt_runner import build, copy_fixtures, query

pytestmark = pytest.mark.dbt


def test_committees_are_principal_and_authorized_only(built):
    rows = set(query(built, "select candidate_id, committee_id, designation, has_other_candidate_ids from committees"))
    assert rows == {
        ("S6XX00001", "C90000005", "P", False),
        ("S4MI00002", "C90000007", "P", False),
        ("H6XX01001", "C90000001", "P", False),
        ("H6XX01001", "C90000002", "A", False),
        ("H6XX02002", "C90000003", "P", False),
        ("H6XX03003", "C90000004", "P", False),
        ("H6XX04004", "C90000006", "P", True),
    }


def test_a_committee_under_several_candidate_ids_counts_once_under_fecs_owner(built):
    rows = query(
        built,
        "select candidate_id, donor_kind, amount_cents from contributions"
        " where committee_id = 'C90000006' order by donor_kind",
    )
    assert rows == [("H6XX04004", "committee", 150000), ("H6XX04004", "individual", 40000)]


def test_joint_committees_are_out(built):
    committees = {r[0] for r in query(built, "select distinct committee_id from contributions")}
    assert "C90000009" not in committees


def test_two_committees_one_candidate(built):
    [(n,)] = query(
        built,
        "select count(distinct committee_id) from contributions"
        " where candidate_id = 'H6XX01001' and donor_kind = 'individual'",
    )
    assert n == 2


def test_committee_rows_name_the_giving_committee(built):
    rows = set(
        query(
            built,
            "select donor_committee_id, committee_id, candidate_id, amount_cents, contributor_name"
            " from contributions where donor_kind = 'committee'",
        )
    )
    assert rows == {
        ("C00797670", "C90000001", "H6XX01001", 500000, "PLACEHOLDER TRACKED PAC"),
        ("C90000101", "C90000001", "H6XX01001", 100000, "PLACEHOLDER CORPORATION PAC"),
        ("C90000101", "C90000004", "H6XX03003", 200000, "PLACEHOLDER CORPORATION PAC"),
        ("C90000101", "C90000006", "H6XX04004", 150000, "PLACEHOLDER CORPORATION PAC"),
    }


def test_every_row_keeps_its_source(built):
    rows = query(built, "select source_file, count(*) from contributions group by 1 order by 1")
    assert rows == [("indiv", 7), ("oth", 1), ("pas2", 4)]


def test_published_tables_are_written_as_parquet(built):
    assert (built / "published" / "contributions.parquet").exists()


def test_duplicate_source_id_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    indiv = raw / "2026" / "indiv" / "itcont.txt"
    first_row = indiv.read_text().splitlines()[0]
    with indiv.open("a") as file:
        file.write(first_row + "\n")
    result = build(raw, tmp_path)
    assert result.returncode != 0
    assert "unique_contributions_source_id" in result.stdout


def test_house_candidates_show_names_as_the_site_does(built):
    rows = query(
        built,
        "select candidate_id, filed_name, display_name, party, state, district, is_incumbent"
        " from candidates order by 1",
    )
    assert rows[0] == ("H6XX01001", "PLACEHOLDER, ALEX", "Alex Placeholder", "DEM", "MI", "01", True)
    assert [r[6] for r in rows[1:]] == [False, False, False, True, False]
    assert [r[0] for r in rows] == ["H6XX01001", "H6XX02002", "H6XX03003", "H6XX04004", "S4MI00002", "S6XX00001"]


def test_contributions_keep_their_filing_number(built):
    rows = dict(query(built, "select source_id, file_number from contributions"))
    assert rows["4000000000000000001"] == "9000001"
    assert rows["4100000000000000001"] == "9000101"


def test_individual_rows_keep_city_and_committee_rows_have_none(built):
    rows = set(query(built, "select donor_kind, city is null from contributions"))
    assert rows == {("individual", False), ("committee", True), ("refund", True)}


def test_blanks_fec_filed_stay_null_and_the_build_passes(tmp_path):
    raw = copy_fixtures(tmp_path)
    candidates = raw / "2026" / "cn" / "cn.txt"
    filed = candidates.read_text().replace(
        "H6XX04004|PLACEHOLDER, DANA|DEM|2026|MI|H|04|", "H6XX04004|||2026|MI|H||"
    )
    candidates.write_text(filed)
    result = build(raw, tmp_path)
    assert result.returncode == 0, result.stdout
    row = query(
        tmp_path,
        "select filed_name, display_name, party, state, district"
        " from candidates where candidate_id = 'H6XX04004'",
    )
    assert row == [(None, None, None, "MI", None)]
