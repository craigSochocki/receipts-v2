import pytest
from dbt_runner import FIXTURES, run_dbt

pytestmark = pytest.mark.dbt


def test_dbt_parses(tmp_path):
    result = run_dbt(FIXTURES, tmp_path, "parse")
    assert result.returncode == 0, result.stdout
