"""FEC's closed cycles, stored once a month and restored every night.

The monthly run stores each zip once by checksum under closed/,
outside raw/'s seven-day lifecycle rule, then its manifest, and
points closed/latest.json at it. The nightly build restores the
latest month's files into its raw folder and checks every byte
against that manifest. Before the first monthly run, the nightly
fetches the closed cycles from FEC itself.
"""

import json
import logging
import zipfile
from pathlib import Path

from fec.closed_cycles import MANIFEST, fetch_closed
from publish.canonical import digest, file_digest
from publish.store import JSON, ObjectDiffers, ObjectStore

LATEST_CLOSED = "closed/latest.json"
ZIP = "application/zip"


class ClosedChecksumMismatch(Exception):
    """A stored closed-cycle file disagrees with the manifest that listed it."""


def store_closed(store: ObjectStore, raw_dir: Path) -> str:
    """Stores the month's zips and manifest; returns the manifest's key."""
    manifest = (raw_dir / MANIFEST).read_bytes()
    for entry in json.loads(manifest)["files"]:
        path = raw_dir / entry["zip_path"]
        if file_digest(path) != entry["zip_sha256"]:
            raise ClosedChecksumMismatch(f"{entry['zip_path']} does not match its manifest")
        store.put_file_once(zip_key(entry), path, entry["zip_sha256"], ZIP)
    key = f"closed/manifests/{digest(manifest)}.json"
    if not store.put_once(key, manifest, JSON) and store.get(key) != manifest:
        raise ObjectDiffers(f"{key} already exists with another manifest")
    store.put(LATEST_CLOSED, json.dumps({"manifest": key}).encode(), JSON)
    logging.info(f"closed cycles stored under {key}")
    return key


def restore_closed(store: ObjectStore, raw_dir: Path, current: int) -> None:
    latest = store.get(LATEST_CLOSED)
    if latest is None:
        logging.warning("no closed cycles stored yet, so fetching them from FEC")
        fetch_closed(current, raw_dir)
        return
    key = json.loads(latest)["manifest"]
    manifest = store.get(key)
    if manifest is None:
        raise SystemExit(f"{LATEST_CLOSED} names {key}, which the bucket doesn't have")
    raw_dir.mkdir(parents=True, exist_ok=True)
    for entry in json.loads(manifest)["files"]:
        restore_file(store, raw_dir, entry)
    (raw_dir / MANIFEST).write_bytes(manifest)
    logging.info(f"closed cycles restored from {key}")


def restore_file(store: ObjectStore, raw_dir: Path, entry: dict) -> None:
    zip_path, path = raw_dir / entry["zip_path"], raw_dir / entry["path"]
    zipped = store.get(zip_key(entry))
    if zipped is None:
        raise SystemExit(f"{entry['path']}: its zip is missing from the bucket")
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    zip_path.write_bytes(zipped)
    if file_digest(zip_path) != entry["zip_sha256"]:
        raise ClosedChecksumMismatch(f"{entry['path']}: the stored zip changed")
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract(path.name, path.parent)
    if file_digest(path) != entry["sha256"]:
        raise ClosedChecksumMismatch(f"{entry['path']}: the file inside the stored zip changed")


def zip_key(entry: dict) -> str:
    return f"closed/{entry['zip_sha256']}.zip"
