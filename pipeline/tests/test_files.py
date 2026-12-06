from pathlib import Path

from fec.files import DIRECT_FILES


def test_committee_summary_is_registered():
    entry = DIRECT_FILES["committee_summary"]
    assert entry.url(2026) == "https://www.fec.gov/files/bulk-downloads/2026/committee_summary_2026.csv"
    assert entry.pinned_path(2026) == Path("data/fec/2026/committee_summary/committee_summary_2026.csv")
