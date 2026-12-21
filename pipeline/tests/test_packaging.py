from importlib.metadata import distribution
from pathlib import Path


def test_installed_packages_match_pipeline():
    # pytest adds pipeline/ to sys.path, so imports alone would hide missing packages.
    pipeline = Path(__file__).resolve().parents[1]
    expected = {path.parent.name for path in pipeline.glob("*/__init__.py")}
    installed = distribution("receipts-v2").read_text("top_level.txt")
    assert installed is not None
    assert set(installed.splitlines()) == expected
