import io
import json
import os
import urllib.request
import zipfile
from dataclasses import asdict
from pathlib import Path

import pytest

from fec.fetch_raw import IncompleteDownload, describe_packed, fetch_raw
from publish.__main__ import publish_raw
from publish.reuse import last_night, newest, restore_night
from publish.store import LocalStore
from votes.files import pack

CN_URL = "https://www.fec.gov/files/bulk-downloads/2026/cn26.zip"
SUMMARY_URL = "https://www.fec.gov/files/bulk-downloads/2026/committee_summary_2026.csv"
CN_TEXT = "H6XX01001|PLACEHOLDER, ALEX|DEM\n"
SUMMARY_TEXT = "CMTE_ID,INDV_ITEM_CONTB\nC90000001,2400.50\n"


def zipped(name: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, text)
    return buffer.getvalue()


class Response(io.BytesIO):
    def __init__(self, body: bytes, headers: dict[str, str]) -> None:
        super().__init__(body)
        self.headers = headers


class FakeFec:
    """Serves each file with the headers FEC's server sends; records every GET and HEAD."""

    def __init__(self, monkeypatch) -> None:
        self.files = {
            CN_URL: zipped("cn.txt", CN_TEXT),
            SUMMARY_URL: SUMMARY_TEXT.encode(),
        }
        self.last_modified = {url: "Mon, 07 Dec 2026 06:00:00 GMT" for url in self.files}
        self.gets: list[str] = []
        self.heads: list[str] = []
        self.announce_extra_bytes = 0
        monkeypatch.setattr("urllib.request.urlopen", self.urlopen)

    def headers(self, url: str) -> dict[str, str]:
        length = len(self.files[url]) + self.announce_extra_bytes
        return {"Last-Modified": self.last_modified[url], "Content-Length": str(length)}

    def urlopen(self, request: str | urllib.request.Request) -> Response:
        if isinstance(request, urllib.request.Request):
            assert request.get_method() == "HEAD"
            self.heads.append(request.full_url)
            return Response(b"", self.headers(request.full_url))
        self.gets.append(request)
        return Response(self.files[request], self.headers(request))


@pytest.fixture
def fec(monkeypatch) -> FakeFec:
    return FakeFec(monkeypatch)


def fetch_night(tmp_path: Path, name: str, snapshot: str, reuse: bool) -> list[dict]:
    """One night: fetch into its own folder, then store it in the shared bucket."""
    bucket = LocalStore(tmp_path / "bucket")
    raw_dir = tmp_path / name
    fetch_raw(["cn", "committee_summary"], 2026, raw_dir, last_night(bucket) if reuse else None)
    publish_raw(bucket, raw_dir, snapshot)
    return json.loads((raw_dir / "manifest.json").read_text())["files"]


def test_the_manifest_records_what_fec_said_about_each_download(tmp_path, fec):
    cn, summary = fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    assert cn["source"] == {
        "last_modified": "Mon, 07 Dec 2026 06:00:00 GMT",
        "etag": None,
        "bytes": len(fec.files[CN_URL]),
    }
    assert summary["source"]["bytes"] == len(SUMMARY_TEXT)
    assert cn["reused_from"] is None


def test_an_unchanged_file_is_restored_from_last_nights_copy_not_downloaded(tmp_path, fec):
    first = fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    fec.gets.clear()
    second = fetch_night(tmp_path, "night2", "2026-12-08", reuse=True)
    assert fec.gets == []
    assert sorted(fec.heads) == [CN_URL, SUMMARY_URL]
    assert [entry["reused_from"] for entry in second] == ["2026-12-07", "2026-12-07"]
    for before, after in zip(first, second, strict=True):
        assert (after["sha256"], after["zip_sha256"], after["rows"]) == (
            before["sha256"], before["zip_sha256"], before["rows"]
        )
    assert (tmp_path / "night2/2026/cn/cn.txt").read_text() == CN_TEXT
    assert (tmp_path / "night2/2026/committee_summary/committee_summary_2026.csv").read_text() == SUMMARY_TEXT


def test_a_file_fec_republished_is_downloaded_again(tmp_path, fec):
    fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    fec.gets.clear()
    fec.last_modified[CN_URL] = "Tue, 08 Dec 2026 06:00:00 GMT"
    cn, summary = fetch_night(tmp_path, "night2", "2026-12-08", reuse=True)
    assert fec.gets == [CN_URL]
    assert (cn["reused_from"], summary["reused_from"]) == (None, "2026-12-07")
    assert cn["source"]["last_modified"] == "Tue, 08 Dec 2026 06:00:00 GMT"


def test_a_stored_copy_that_expired_is_downloaded_again(tmp_path, fec):
    first = fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    (tmp_path / "bucket/raw" / f"{first[0]['zip_sha256']}.zip").unlink()
    fec.gets.clear()
    cn, _ = fetch_night(tmp_path, "night2", "2026-12-08", reuse=True)
    assert fec.gets == [CN_URL] and cn["reused_from"] is None


def test_a_damaged_stored_copy_is_downloaded_again(tmp_path, fec):
    first = fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    stored = tmp_path / "bucket/raw" / f"{first[1]['sha256']}.csv"
    stored.write_text("C90000001,0\n")
    fec.gets.clear()
    _, summary = fetch_raw(
        ["cn", "committee_summary"], 2026, tmp_path / "night2", last_night(LocalStore(tmp_path / "bucket"))
    )
    assert fec.gets == [SUMMARY_URL] and summary.reused_from is None
    assert (tmp_path / "night2/2026/committee_summary/committee_summary_2026.csv").read_text() == SUMMARY_TEXT


def test_a_file_fec_gives_no_date_for_is_always_downloaded(tmp_path, fec, monkeypatch):
    fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    fec.gets.clear()
    monkeypatch.setattr(fec, "headers", lambda url: {"Content-Length": str(len(fec.files[url]))})
    fetch_night(tmp_path, "night2", "2026-12-08", reuse=True)
    assert sorted(fec.gets) == [CN_URL, SUMMARY_URL]


def test_a_download_shorter_than_fec_announced_fails(tmp_path, fec):
    fec.announce_extra_bytes = 10
    with pytest.raises(IncompleteDownload):
        fetch_raw(["committee_summary"], 2026, tmp_path)


def test_the_first_night_with_an_empty_bucket_downloads_everything(tmp_path, fec):
    fetch_night(tmp_path, "night1", "2026-12-07", reuse=True)
    assert sorted(fec.gets) == [CN_URL, SUMMARY_URL]


def test_the_newest_night_counts_runs_as_numbers():
    assert newest({"2026-12-07", "2026-12-07.9", "2026-12-07.10", "2026-12-06.12"}) == "2026-12-07.10"
    assert newest(set()) is None


def test_a_whole_night_is_restored_with_no_request_to_fec(tmp_path, fec):
    first = fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    fec.gets.clear()
    fec.heads.clear()
    restored = tmp_path / "restored"
    assert restore_night(LocalStore(tmp_path / "bucket"), restored) == "2026-12-07"
    assert (fec.gets, fec.heads) == ([], [])
    assert json.loads((restored / "manifest.json").read_text())["files"] == first
    assert (restored / "2026/cn/cn.txt").read_text() == CN_TEXT
    # The restored folder can be stored again as a new night.
    assert publish_raw(LocalStore(tmp_path / "bucket"), restored, "2026-12-08") == "2026-12-08"


def test_restoring_a_night_fails_when_the_bucket_has_none(tmp_path):
    with pytest.raises(SystemExit, match="no earlier night"):
        restore_night(LocalStore(tmp_path / "bucket"), tmp_path / "raw")


def test_a_restored_night_unpacks_each_zip_of_many_files_for_the_build(tmp_path):
    raw_dir = tmp_path / "night1"
    bills = raw_dir / "2026/govinfo_bills/119/hr"
    bills.mkdir(parents=True)
    (bills / "BILLSTATUS-119hr1.xml").write_text("<billStatus/>")
    archive = pack(bills)
    packed = describe_packed("govinfo_bills", "https://www.govinfo.gov/hr.zip", archive, raw_dir)
    (raw_dir / "manifest.json").write_text(json.dumps({"files": [asdict(packed)]}))
    publish_raw(LocalStore(tmp_path / "bucket"), raw_dir, "2026-12-14")

    restored = tmp_path / "restored"
    restore_night(LocalStore(tmp_path / "bucket"), restored)

    assert (restored / "2026/govinfo_bills/119/hr/BILLSTATUS-119hr1.xml").read_text() == "<billStatus/>"


def test_a_dry_run_fetches_one_source_over_a_restored_night_and_keeps_the_rest(tmp_path, fec):
    fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    raw_dir = tmp_path / "dry_run"
    restore_night(LocalStore(tmp_path / "bucket"), raw_dir)
    fec.gets.clear()

    fetch_raw(["committee_summary"], 2026, raw_dir, keep_others=True)

    assert fec.gets == [SUMMARY_URL]
    files = json.loads((raw_dir / "manifest.json").read_text())["files"]
    assert [entry["key"] for entry in files] == ["cn", "committee_summary"]
    assert (raw_dir / "2026/cn/cn.txt").read_text() == CN_TEXT


def test_a_file_stored_on_an_earlier_night_is_kept_another_7_days_by_each_night_that_uses_it(tmp_path, fec):
    fetch_night(tmp_path, "night1", "2026-12-07", reuse=False)
    copies = list((tmp_path / "bucket/raw").iterdir())
    for copy in copies:
        os.utime(copy, (0, 0))  # as if uploaded long ago

    fetch_night(tmp_path, "night2", "2026-12-08", reuse=True)

    assert all(copy.stat().st_mtime > 0 for copy in copies)
