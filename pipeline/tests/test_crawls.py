import json
import zipfile
from dataclasses import asdict
from pathlib import Path

import pytest

from fec.fetch_plan import CRAWL_RUN, CRAWLS, WITHOUT_CRAWLS
from fec.fetch_raw import describe_packed
from publish.__main__ import publish_raw
from publish.canonical import file_digest
from publish.crawls import restore_crawls, store_crawls
from publish.reuse import last_night
from publish.store import LocalStore
from votes.files import pack

ROSTER_URL = "https://example.org/legislators.csv"
PAGES_URL = "https://{site}/ and its issues pages for each serving member's campaign site"


def saved_pages(raw_dir: Path, text: str) -> dict:
    """A crawl's zip of saved campaign pages, as the fetch writes it."""
    folder = raw_dir / "2026/campaign_pages/sites"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "example.org.html").write_text(text)
    return asdict(describe_packed("campaign_pages", PAGES_URL, pack(folder, "*.html"), raw_dir))


def roster(raw_dir: Path) -> dict:
    path = raw_dir / "2026/legislators/legislators.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("bioguide_id\nX000001\n")
    return {
        "key": "legislators",
        "url": ROSTER_URL,
        "path": "2026/legislators/legislators.csv",
        "sha256": file_digest(path),
        "rows": 1,
        "bytes": path.stat().st_size,
    }


def night(tmp_path: Path, name: str, snapshot: str, pages: str) -> None:
    """A nightly run that crawled the pages itself, as every night did before the split."""
    raw_dir = tmp_path / name
    files = [roster(raw_dir), saved_pages(raw_dir, pages)]
    (raw_dir / "manifest.json").write_text(json.dumps({"files": files}))
    publish_raw(LocalStore(tmp_path / "bucket"), raw_dir, snapshot)


def crawl_run(tmp_path: Path, name: str, pages: str) -> str:
    raw_dir = tmp_path / name
    files = [roster(raw_dir), saved_pages(raw_dir, pages)]
    (raw_dir / "manifest.json").write_text(json.dumps({"files": files}))
    return store_crawls(LocalStore(tmp_path / "bucket"), raw_dir)


def test_the_nightly_fetches_everything_but_the_crawls_and_the_crawl_run_fetches_what_they_read():
    assert not set(WITHOUT_CRAWLS) & set(CRAWLS)
    assert CRAWL_RUN[-len(CRAWLS) :] == CRAWLS
    assert {"cn", "legislators"} <= set(CRAWL_RUN)


def test_a_crawl_run_stores_only_the_crawls_under_its_own_manifest(tmp_path):
    crawl_id = crawl_run(tmp_path, "crawl1", "<p>Lower costs</p>")

    bucket = LocalStore(tmp_path / "bucket")
    manifest = json.loads(bucket.get(f"crawls/manifests/{crawl_id}.json"))
    assert [entry["key"] for entry in manifest["files"]] == ["campaign_pages"]
    assert last_night(bucket) is None  # a crawl run is not a night


def test_the_nightly_puts_back_the_newest_crawls_not_last_nights(tmp_path):
    night(tmp_path, "night1", "2026-12-14", "<p>Old page</p>")
    crawl_run(tmp_path, "crawl1", "<p>New page</p>")

    raw_dir = tmp_path / "night2"
    assert restore_crawls(LocalStore(tmp_path / "bucket"), raw_dir) == 1

    assert (raw_dir / "2026/campaign_pages/sites/example.org.html").read_text() == "<p>New page</p>"
    files = json.loads((raw_dir / "manifest.json").read_text())["files"]
    assert [entry["key"] for entry in files] == ["campaign_pages"]


def test_before_the_first_crawl_run_the_nightly_puts_back_last_nights_crawls(tmp_path):
    night(tmp_path, "night1", "2026-12-14", "<p>Old page</p>")

    raw_dir = tmp_path / "night2"
    restore_crawls(LocalStore(tmp_path / "bucket"), raw_dir)

    assert (raw_dir / "2026/campaign_pages/sites/example.org.html").read_text() == "<p>Old page</p>"


def test_with_no_crawls_stored_the_nightly_is_told_to_crawl_itself(tmp_path):
    with pytest.raises(SystemExit, match="no site crawls"):
        restore_crawls(LocalStore(tmp_path / "bucket"), tmp_path / "night1")


def test_a_fetch_picks_up_the_newest_crawl_runs_pages_and_keeps_last_nights_other_files(tmp_path):
    night(tmp_path, "night1", "2026-12-14", "<p>Old page</p>")
    crawl_run(tmp_path, "crawl1", "<p>New page</p>")

    stored = last_night(LocalStore(tmp_path / "bucket"))

    assert stored is not None and stored.snapshot_id == "2026-12-14"
    assert stored.find("legislators", ROSTER_URL) is not None
    pages = stored.find("campaign_pages", PAGES_URL)
    assert pages is not None and stored.restore(pages, tmp_path / "fetch")
    with zipfile.ZipFile(tmp_path / "fetch" / pages["path"]) as archive:
        assert archive.read("example.org.html") == b"<p>New page</p>"
