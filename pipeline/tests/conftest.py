import pytest
from dbt_runner import FIXTURES, build
from sharding import pytest_collection_modifyitems  # noqa: F401  (splits CI jobs)


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """The dbt project built once on the fixture world; tests read its DuckDB file."""
    work_dir = tmp_path_factory.mktemp("built")
    result = build(FIXTURES, work_dir)
    assert result.returncode == 0, result.stdout
    return work_dir
