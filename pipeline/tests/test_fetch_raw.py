import hashlib
import io
import json
import logging
import zipfile
from dataclasses import dataclass

import pytest

from fec.fetch_raw import ChecksumMismatch, fetch_raw

CN_TEXT = "H6XX01001|PLACEHOLDER, ALEX|DEM\nH6XX02002|PLACEHOLDER, BLAIR|REP\n"
SUMMARY_TEXT = "CMTE_ID,INDV_ITEM_CONTB\nC90000001,2400.50\n"
REFUND_ROW = "C90000001|N|Q1|P2026|1|22Z|PAC|PLACEHOLDER PAC|||||||500|C90000009|T1|1||||41\n"
TRANSFER_ROW = "C90000001|N|Q1|P2026|1|18K|PAC|PLACEHOLDER PAC|||||||500|C90000009|T2|1||||42\n"


@dataclass(frozen=True)
class FakeFec:
    cn_text: str
    summary_text: str
    requested: list[str]


@pytest.fixture
def fake_fec(monkeypatch):
    def zipped(name: str, text: str) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr(name, text)
        return buffer.getvalue()

    served = {
        "https://www.fec.gov/files/bulk-downloads/2026/cn26.zip": zipped("cn.txt", CN_TEXT),
        "https://www.fec.gov/files/bulk-downloads/2026/committee_summary_2026.csv": SUMMARY_TEXT.encode(),
        "https://www.fec.gov/files/bulk-downloads/2026/oth26.zip": zipped("itoth.txt", REFUND_ROW + TRANSFER_ROW),
    }
    requested: list[str] = []

    def urlopen(url):
        requested.append(url)
        return io.BytesIO(served[url])

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return FakeFec(cn_text=CN_TEXT, summary_text=SUMMARY_TEXT, requested=requested)


def test_fetch_raw_lays_files_out_like_data_fec(tmp_path, fake_fec):
    fetch_raw(["cn", "committee_summary"], 2026, tmp_path)
    assert (tmp_path / "2026/cn/cn.txt").read_text() == fake_fec.cn_text
    assert (tmp_path / "2026/committee_summary/committee_summary_2026.csv").read_text() == fake_fec.summary_text


def test_fetch_raw_logs_each_source_runtime(tmp_path, fake_fec, caplog):
    with caplog.at_level(logging.INFO):
        fetch_raw(["cn"], 2026, tmp_path)

    assert "cn: completed; manifest_files=1 in " in caplog.text


def test_fetch_raw_logs_runtime_and_preserves_a_source_failure(tmp_path, monkeypatch, caplog):
    def fail_fetch(*_args):
        raise RuntimeError("fetch failed")

    monkeypatch.setattr("fec.fetch_raw.fetch_key", fail_fetch)
    with caplog.at_level(logging.INFO), pytest.raises(RuntimeError, match="fetch failed"):
        fetch_raw(["cn"], 2026, tmp_path)

    assert "cn: failed in " in caplog.text


def test_manifest_records_checksum_and_rows(tmp_path, fake_fec):
    fetch_raw(["cn"], 2026, tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    [cn] = manifest["files"]
    assert manifest["cycle"] == 2026
    assert cn["sha256"] == hashlib.sha256(fake_fec.cn_text.encode()).hexdigest()
    assert cn["rows"] == 2
    assert cn["bytes"] == len(fake_fec.cn_text.encode())
    assert cn["path"] == "2026/cn/cn.txt"
    assert cn["url"] == "https://www.fec.gov/files/bulk-downloads/2026/cn26.zip"


def test_no_temp_folder_is_left_behind_and_the_zip_sits_beside_its_file(tmp_path, fake_fec):
    fetch_raw(["cn"], 2026, tmp_path)
    left = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file())
    assert left == ["2026/cn/cn.txt", "2026/cn/cn26.zip", "manifest.json"]


def test_manifest_records_the_zip_as_downloaded(tmp_path, fake_fec):
    fetch_raw(["cn", "committee_summary"], 2026, tmp_path)
    cn, summary = json.loads((tmp_path / "manifest.json").read_text())["files"]
    zipped = (tmp_path / cn["zip_path"]).read_bytes()
    assert cn["zip_path"] == "2026/cn/cn26.zip"
    assert cn["zip_sha256"] == hashlib.sha256(zipped).hexdigest() and cn["zip_bytes"] == len(zipped)
    assert zipfile.ZipFile(tmp_path / cn["zip_path"]).read("cn.txt").decode() == fake_fec.cn_text
    assert (summary["zip_path"], summary["zip_sha256"], summary["zip_bytes"]) == (None, None, None)


RACES_TEXT = "race_id,chamber,status\nH-MI-11,house,final\n"
CALL_THE_MAP = "https://www.callthemap.com/results/data/2026"


def publisher_manifest(races_sha256: str) -> bytes:
    races = {"path": "races.csv", "url": "/results/data/2026/races.csv", "sha256": races_sha256}
    return json.dumps({"schema_version": "ctm-results-open-data-v2", "files": [races]}).encode()


def serve_call_the_map(monkeypatch, manifest: bytes) -> list[str]:
    served = {f"{CALL_THE_MAP}/races.csv": RACES_TEXT.encode(), f"{CALL_THE_MAP}/manifest.json": manifest}
    requested: list[str] = []

    def urlopen(url):
        requested.append(url)
        return io.BytesIO(served[url])

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return requested


def test_call_the_map_races_land_beside_its_manifest_when_the_checksums_match(tmp_path, monkeypatch):
    serve_call_the_map(monkeypatch, publisher_manifest(hashlib.sha256(RACES_TEXT.encode()).hexdigest()))
    fetch_raw(["callthemap"], 2026, tmp_path)
    races, manifest = json.loads((tmp_path / "manifest.json").read_text())["files"]
    assert (tmp_path / "2026/callthemap/races.csv").read_text() == RACES_TEXT
    assert (races["key"], races["path"], races["url"]) == (
        "callthemap", "2026/callthemap/races.csv", f"{CALL_THE_MAP}/races.csv"
    )
    assert (manifest["key"], manifest["path"]) == ("callthemap_manifest", "2026/callthemap/manifest.json")


def test_a_races_file_that_disagrees_with_its_manifest_fails_naming_both_checksums(tmp_path, monkeypatch):
    requested = serve_call_the_map(monkeypatch, publisher_manifest("0" * 64))
    with pytest.raises(ChecksumMismatch) as caught:
        fetch_raw(["callthemap"], 2026, tmp_path)
    assert "0" * 64 in str(caught.value)
    assert hashlib.sha256(RACES_TEXT.encode()).hexdigest() in str(caught.value)
    assert requested.count(f"{CALL_THE_MAP}/races.csv") == 2  # one refetch, in case it published between downloads


def manifest_entry(key: str, path: str, sha256: str) -> dict:
    return {
        "key": key,
        "url": "https://example.invalid/" + path,
        "path": path,
        "sha256": sha256,
        "rows": 1,
        "bytes": 1,
        "zip_path": None,
        "zip_sha256": None,
        "zip_bytes": None,
        "source": None,
    }


def test_a_kept_entry_for_a_file_fetched_again_tonight_is_dropped(tmp_path, monkeypatch):
    # Last night's manifest, restored by a dry run: a stale entry for Call the
    # Map's manifest (its key is never in the fetch set) and one untouched source.
    stale = manifest_entry("callthemap_manifest", "2026/callthemap/manifest.json", "0" * 64)
    untouched = manifest_entry("cn", "2026/cn/cn.txt", "1" * 64)
    last_night = {
        "cycle": 2026,
        "fetched_at": "2026-12-19T00:00:00-05:00",
        "files": [stale, untouched],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(last_night))
    manifest = publisher_manifest(hashlib.sha256(RACES_TEXT.encode()).hexdigest())
    serve_call_the_map(monkeypatch, manifest)

    fetch_raw(["callthemap"], 2026, tmp_path, keep_others=True)

    files = json.loads((tmp_path / "manifest.json").read_text())["files"]
    manifests = [entry for entry in files if entry["path"] == "2026/callthemap/manifest.json"]
    assert len(manifests) == 1
    downloaded = (tmp_path / "2026/callthemap/manifest.json").read_bytes()
    assert manifests[0]["sha256"] == hashlib.sha256(downloaded).hexdigest()
    assert [entry for entry in files if entry["key"] == "cn"] == [untouched]


def test_the_legislators_roster_lands_under_its_key_with_the_members_who_left(tmp_path, monkeypatch):
    base = "https://unitedstates.github.io/congress-legislators"
    served = {
        f"{base}/legislators-current.json": b'[{"id": {"bioguide": "P000001"}}]',
        f"{base}/legislators-historical.json": b'[{"id": {"bioguide": "P000009"}}]',
    }
    monkeypatch.setattr("urllib.request.urlopen", lambda requested: io.BytesIO(served[requested]))
    current, historical = fetch_raw(["legislators"], 2026, tmp_path)
    assert (current.key, current.path) == ("legislators", "2026/legislators/legislators-current.json")
    assert historical.path == "2026/legislators/legislators-historical.json"
    for entry in (current, historical):
        assert (tmp_path / entry.path).read_bytes() == served[entry.url]


def test_the_committee_to_committee_file_keeps_only_refunds_to_committees(tmp_path, fake_fec):
    [oth] = fetch_raw(["oth"], 2026, tmp_path)
    assert (tmp_path / "2026/oth/itoth.txt").read_text() == REFUND_ROW
    assert oth.zip_path == "2026/oth/refunds-oth26.zip"
