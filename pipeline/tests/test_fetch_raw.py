import hashlib
import io
import json
import zipfile
from dataclasses import dataclass

import pytest

from fec.fetch_raw import fetch_raw

CN_TEXT = "H6XX01001|PLACEHOLDER, ALEX|DEM\nH6XX02002|PLACEHOLDER, BLAIR|REP\n"
SUMMARY_TEXT = "CMTE_ID,INDV_ITEM_CONTB\nC90000001,2400.50\n"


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


def test_no_zip_or_temp_folder_is_left_behind(tmp_path, fake_fec):
    fetch_raw(["cn"], 2026, tmp_path)
    left = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file())
    assert left == ["2026/cn/cn.txt", "manifest.json"]
