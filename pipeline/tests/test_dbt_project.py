import pytest
from dbt_runner import DBT_PROJECT, FIXTURES, install_packages, run_dbt

pytestmark = pytest.mark.dbt


def test_dbt_parses(tmp_path):
    assert install_packages(FIXTURES, tmp_path, DBT_PROJECT).returncode == 0
    result = run_dbt(FIXTURES, tmp_path, "parse")
    assert result.returncode == 0, result.stdout
