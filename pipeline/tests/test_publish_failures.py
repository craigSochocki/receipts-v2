from pathlib import Path

import duckdb

from publish.failures import main


def test_prints_each_caught_row_with_the_line_fec_filed(tmp_path: Path, capsys):
    database = tmp_path / "receipts.duckdb"
    with duckdb.connect(str(database)) as connection:
        connection.execute("create schema main_dbt_test__audit")
        connection.execute(
            "create table main_dbt_test__audit.not_null_house_candidates_party as"
            " select 'H6XX09009' as candidate_id, null as party"
        )
        connection.execute("create table main_dbt_test__audit.unique_house_candidates_candidate_id (x int)")
    candidates = tmp_path / "cn.txt"
    candidates.write_text("H6XX01001|PLACEHOLDER, ALEX|DEM\nH6XX09009||\n")

    assert main([str(database), str(candidates)]) == 0

    out = capsys.readouterr().out
    assert "not_null_house_candidates_party: 1 row(s)" in out
    assert "filed: H6XX09009||" in out
    assert "unique_house_candidates_candidate_id" not in out
    assert "H6XX01001" not in out
