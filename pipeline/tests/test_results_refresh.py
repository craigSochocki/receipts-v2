"""The daily refresh of the pinned general results: replaced and committed only when the file changed."""

import hashlib
import io
import json

import pytest

import results.refresh
from fec.fetch_raw import ChecksumMismatch
from results.refresh import refresh

RACES = b"race_id,candidate\nLA-05,Gabe Firment\nLA-06,Blake Miguez\n"
SHA256 = hashlib.sha256(RACES).hexdigest()


@pytest.fixture
def commits(monkeypatch):
    made: list[tuple] = []
    monkeypatch.setattr(results.refresh, "commit", lambda paths, message: made.append((paths, message)))
    return made


def serve(monkeypatch, listed: str = SHA256) -> None:
    manifest = json.dumps({"files": [{"path": "races.csv", "sha256": listed}]}).encode()
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda url: io.BytesIO(manifest if url.endswith("manifest.json") else RACES),
    )


def pin(root, sha256: str):
    folder = root / "data/results/2026/general"
    folder.mkdir(parents=True)
    (folder / "races.csv").write_text("the old pin")
    (folder / "SOURCE.md").write_text(f"SHA-256: {sha256}\n")
    return folder


def test_a_changed_file_replaces_the_pin_and_its_note(tmp_path, monkeypatch, commits):
    folder = pin(tmp_path, "0" * 64)
    serve(monkeypatch)
    refresh(2026, tmp_path)
    assert (folder / "races.csv").read_bytes() == RACES
    note = (folder / "SOURCE.md").read_text()
    assert f"SHA-256: {SHA256}\n" in note and "Rows: 2\n" in note
    [(paths, message)] = commits
    assert paths == [folder / "races.csv", folder / "SOURCE.md"]
    assert message == f"data: refresh 2026 general election results (00000000... -> {SHA256[:8]}...)"


def test_an_unchanged_file_leaves_the_pin_alone(tmp_path, monkeypatch, commits):
    folder = pin(tmp_path, SHA256)
    serve(monkeypatch)
    refresh(2026, tmp_path)
    assert (folder / "races.csv").read_text() == "the old pin"
    assert commits == []


def test_a_file_its_manifest_does_not_vouch_for_never_reaches_the_pin(tmp_path, monkeypatch, commits):
    folder = pin(tmp_path, "0" * 64)
    serve(monkeypatch, listed="1" * 64)
    with pytest.raises(ChecksumMismatch):
        refresh(2026, tmp_path)
    assert (folder / "races.csv").read_text() == "the old pin"
    assert commits == []
