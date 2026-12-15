"""Last night's FEC downloads, read back from the bucket so an unchanged file needn't be fetched again.

The newest night's manifest says what each file was at FEC (its Last-Modified, ETag
and size) and where its copy is stored under raw/. Copies there expire 7 days after
upload, so a copy can be gone; the fetch then downloads the file as before.
"""

import json
import logging
import zipfile
from pathlib import Path

from publish.canonical import file_digest
from publish.snapshot import SNAPSHOT_ID
from publish.store import ObjectStore, open_store, raw_key
from votes.files import unpack

MANIFESTS = "manifests/"


class StoredNight:
    def __init__(self, store: ObjectStore, snapshot_id: str, manifest: dict) -> None:
        self.store = store
        self.snapshot_id = snapshot_id
        self.manifest = manifest
        self.entries = {(entry["key"], entry["url"]): entry for entry in manifest["files"]}

    def find(self, key: str, url: str) -> dict | None:
        return self.entries.get((key, url))

    def restore(self, entry: dict, raw_dir: Path) -> bool:
        path = raw_dir / entry["path"]
        if not entry.get("zip_path"):
            return self.fetch_checked(raw_key(entry), path, entry["sha256"])
        zip_path = raw_dir / entry["zip_path"]
        if not self.fetch_checked(raw_key(entry), zip_path, entry["zip_sha256"]):
            return False
        with zipfile.ZipFile(zip_path) as archive:
            archive.extract(path.name, path.parent)
        return checked(path, entry["sha256"])

    def fetch_checked(self, key: str, path: Path, sha256: str) -> bool:
        if not self.store.get_file(key, path):
            logging.warning(f"{key}: not in the bucket (raw copies expire after 7 days)")
            return False
        return checked(path, sha256)


def restore_night(store: ObjectStore, raw_dir: Path) -> str:
    """Put the newest night's whole raw folder back, manifest included, so a build can skip the fetch.

    Raises if there is no earlier night or a copy is gone, so the caller can fall back to fetching.
    """
    night = last_night(store)
    if night is None:
        raise SystemExit("no earlier night in the bucket to restore")
    for entry in night.manifest["files"]:
        if not night.restore(entry, raw_dir):
            raise SystemExit(f"{entry['key']}: night {night.snapshot_id} can't be restored in full")
        if is_packed(entry):
            unpack(raw_dir / entry["path"])
    (raw_dir / "manifest.json").write_text(json.dumps(night.manifest, indent=2) + "\n")
    return night.snapshot_id


def is_packed(entry: dict) -> bool:
    """A zip of many files (GovInfo's bills, votes, saved pages) that the build reads unpacked beside it.

    The fetch unpacks these as it saves them; a restored night has to do the same, or the build
    finds no files and its tables come out empty (bill_details had 0 rows in run 49453031100).
    """
    return not entry.get("zip_path") and entry["path"].endswith(".zip")


def checked(path: Path, sha256: str) -> bool:
    if file_digest(path) == sha256:
        return True
    logging.warning(f"{path}: the stored copy doesn't match its checksum")
    path.unlink()
    return False


def newest(snapshot_ids: set[str]) -> str | None:
    """2026-12-07.10 comes after 2026-12-07.9."""

    def order(snapshot_id: str) -> tuple[str, int]:
        day, _, run = snapshot_id.partition(".")
        return day, int(run or 1)

    return max(snapshot_ids, key=order, default=None)


def last_night(store: ObjectStore) -> StoredNight | None:
    ids = {
        Path(key).stem
        for key in store.keys(MANIFESTS)
        if key.endswith(".json") and SNAPSHOT_ID.fullmatch(Path(key).stem)
    }
    snapshot_id = newest(ids)
    if snapshot_id is None:
        logging.info("no earlier night in the bucket, so every file is downloaded")
        return None
    manifest = store.get(f"{MANIFESTS}{snapshot_id}.json")
    if manifest is None:
        return None
    return StoredNight(store, snapshot_id, json.loads(manifest))


def last_night_in(spec: str) -> StoredNight | None:
    return last_night(open_store(spec))
