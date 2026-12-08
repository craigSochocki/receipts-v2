"""CES survey years on Harvard Dataverse: each year's record lands raw with the license it carries."""

import io
import json

import pytest
from dbt_runner import query

from fec.fetch_raw import fetch_raw
from polls import ces


def test_the_window_runs_from_2016_through_2025():
    assert list(ces.DATASETS) == list(range(2016, 2026))


def test_a_year_is_read_from_dataverse_s_dataset_api():
    assert ces.dataset_url(2024) == (
        "https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi%3A10.7910%2FDVN%2FX11EP6"
    )


def test_each_year_lands_under_its_own_folder(tmp_path, monkeypatch):
    record = {"data": {"latestVersion": {"license": {"name": "CC0 1.0", "uri": "http://x"}}}}
    monkeypatch.setattr("urllib.request.urlopen", lambda requested: io.BytesIO(json.dumps(record).encode()))
    raw_files = fetch_raw([ces.KEY], 2026, tmp_path)
    assert [raw_file.path for raw_file in raw_files] == [
        f"2026/ces/{year}/dataset.json" for year in range(2016, 2026)
    ]


def test_a_record_with_custom_terms_names_them():
    record = {"data": {"latestVersion": {"termsOfUse": "No redistribution."}}}
    assert ces.license_of(record) == "custom terms: No redistribution."


def test_each_listed_file_is_described_for_the_log():
    record = {"data": {"latestVersion": {"files": [
        {"restricted": False, "dataFile": {"filename": "common.tab", "filesize": 1200, "tabularData": True}},
        {"restricted": True, "dataFile": {"filename": "guide.pdf", "filesize": 30}},
    ]}}}
    assert ces.file_lines(record) == ["common.tab · 1,200 bytes · table", "guide.pdf · 30 bytes · file · restricted"]


@pytest.mark.dbt
def test_staging_reads_each_year_s_license(built):
    rows = query(built, "select ces_year, license_name from stg_ces__datasets order by ces_year")
    assert rows == [(2016, "Placeholder custom license"), (2024, "CC0 1.0")]


@pytest.mark.dbt
def test_a_year_without_an_open_license_is_named_in_the_nightly_log(built):
    # The placeholder 2016 record carries custom terms; the build warns and still publishes.
    results = json.loads((built / "target" / "run_results.json").read_text())
    [warning] = [r for r in results["results"] if r["unique_id"].startswith("test.receipts.warn_ces_terms_not_open")]
    assert (warning["status"], warning["failures"]) == ("warn", 1)


def test_dataverse_is_asked_with_a_named_user_agent(tmp_path, monkeypatch):
    record = {"data": {"latestVersion": {"license": {"name": "CC0 1.0", "uri": "http://x"}}}}
    seen = []

    def urlopen(requested):
        seen.append(requested)
        return io.BytesIO(json.dumps(record).encode())

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    fetch_raw([ces.KEY], 2026, tmp_path)
    assert all(request.get_header("User-agent", "").startswith("receipts-v2") for request in seen)
    assert all(request.get_header("Accept") == "application/json" for request in seen)
