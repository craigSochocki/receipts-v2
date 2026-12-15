"""Last night's FEC downloads, read back from the bucket so an unchanged file needn't be fetched again.

The newest night's manifest says what each file was at FEC (its Last-Modified, ETag
and size) and where its copy is stored under raw/. Copies there expire 7 days after
upload, so a copy can be gone; the fetch then downloads the file as before.
"""

import json
import logging
import zipfile
from pathlib import Path

from fec.fetch_plan import CRAWLS
from publish.canonical import file_digest
from publish.snapshot import SNAPSHOT_ID
from publish.store import ObjectStore, open_store, raw_key
from votes.files import unpack

MANIFESTS = "manifests/"
# The campaign site crawls run in their own workflow and keep their own manifests (publish.crawls).
CRAWL_MANIFESTS = "crawls/manifests/"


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


def store_downloads(store: ObjectStore, raw_dir: Path, entries: list[dict]) -> None:
    """Store each download by checksum, as raw/<sha256>, after checking it against its entry.

    A copy already stored is refreshed, so the files a night's manifest points at stay restorable for
    7 days after that night, not after the night they were first downloaded.
    """
    for entry in entries:
        if entry.get("zip_path"):
            path, sha256 = raw_dir / entry["zip_path"], entry["zip_sha256"]
        else:
            path, sha256 = raw_dir / entry["path"], entry["sha256"]
        if file_digest(path) != sha256:
            raise SystemExit(f"{path} does not match its checksum in the manifest")
        if store.put_file_once(raw_key(entry), path, sha256, "application/octet-stream"):
            logging.info(f"{entry['key']}: stored")
        else:
            # An unchanged file is stored once, so without this its copy would expire 7 days after
            # its first night while every later manifest still pointed at it (run 49470488538).
            store.refresh(raw_key(entry))
            logging.info(f"{entry['key']}: already stored, kept another 7 days")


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
    """The newest night's manifest, its site crawls swapped for the newest crawl run's.

    The crawls run before the nightly, so their newest record is the one a fetch or a build should start from.
    """
    snapshot_id = newest(ids_in(store, MANIFESTS))
    if snapshot_id is None:
        logging.info("no earlier night in the bucket, so every file is downloaded")
        return None
    manifest = store.get(f"{MANIFESTS}{snapshot_id}.json")
    if manifest is None:
        return None
    return StoredNight(store, snapshot_id, with_newest_crawls(store, json.loads(manifest)))


def with_newest_crawls(store: ObjectStore, manifest: dict) -> dict:
    crawls = newest_crawls(store)
    if crawls is None:
        return manifest
    others = [entry for entry in manifest["files"] if entry["key"] not in CRAWLS]
    return {**manifest, "files": [*others, *crawls["files"]]}


def newest_crawls(store: ObjectStore) -> dict | None:
    """The newest crawl run's manifest, or None before the first one."""
    crawl_id = newest(ids_in(store, CRAWL_MANIFESTS))
    if crawl_id is None:
        return None
    manifest = store.get(f"{CRAWL_MANIFESTS}{crawl_id}.json")
    return None if manifest is None else json.loads(manifest)


def ids_in(store: ObjectStore, prefix: str) -> set[str]:
    return {
        Path(key).stem
        for key in store.keys(prefix)
        if key.endswith(".json") and SNAPSHOT_ID.fullmatch(Path(key).stem)
    }


def last_night_in(spec: str) -> StoredNight | None:
    return last_night(open_store(spec))
