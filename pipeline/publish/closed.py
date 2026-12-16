"""FEC's closed cycles, stored once a month and restored every night.

The monthly run stores each zip once by checksum under closed/,
outside raw/'s seven-day lifecycle rule, then its manifest, and
points closed/latest.json at it. The nightly build restores the
latest month's files into its raw folder and checks every byte
against that manifest. Before the first monthly run, the nightly
fetches the closed cycles from FEC itself, and until a monthly run
has stored the closed Congresses' roll calls, it fetches those itself.
A file family added to the closed cycles after the last monthly run
is fetched from FEC the same way until the next run stores it.

A vote entry's file is itself a zip of vote files, so it is stored
as it is and unpacked whole when restored.
"""

import json
import logging
import zipfile
from dataclasses import asdict
from pathlib import Path

from fec.closed_cycles import (
    CLOSED_KEYS,
    MANIFEST,
    VOTE_KEYS,
    fetch_closed,
    fetch_closed_keys,
    fetch_closed_votes,
)
from publish.canonical import digest, file_digest
from publish.store import JSON, ObjectDiffers, ObjectStore
from votes.files import unpack

LATEST_CLOSED = "closed/latest.json"
ZIP = "application/zip"


class ClosedChecksumMismatch(Exception):
    """A stored closed-cycle file disagrees with the manifest that listed it."""


def store_closed(store: ObjectStore, raw_dir: Path) -> str:
    """Stores the month's zips and manifest; returns the manifest's key."""
    manifest = (raw_dir / MANIFEST).read_bytes()
    for entry in json.loads(manifest)["files"]:
        stored, sha256 = stored_zip(entry)
        if file_digest(raw_dir / stored) != sha256:
            raise ClosedChecksumMismatch(f"{stored} does not match its manifest")
        store.put_file_once(zip_key(entry), raw_dir / stored, sha256, ZIP)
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
    entries = json.loads(manifest)["files"]
    for entry in entries:
        restore_file(store, raw_dir, entry)
    (raw_dir / MANIFEST).write_bytes(manifest)
    logging.info(f"closed cycles restored from {key}")
    stored_keys = {entry["key"] for entry in entries}
    missing = tuple(key for key in CLOSED_KEYS if key not in stored_keys)
    if missing:
        logging.warning(f"{', '.join(missing)} not stored yet, so fetching them from FEC")
        fetched = fetch_closed_keys(missing, current, raw_dir)
        listed = json.loads(manifest)
        listed["files"] += [asdict(raw_file) for raw_file in fetched]
        (raw_dir / MANIFEST).write_text(json.dumps(listed, indent=2) + "\n")
    if not any(entry["key"] in VOTE_KEYS for entry in entries):
        logging.warning("no closed Congresses' roll calls stored yet, so fetching them from the House and Senate")
        fetch_closed_votes(current, raw_dir)


def restore_file(store: ObjectStore, raw_dir: Path, entry: dict) -> None:
    stored, sha256 = stored_zip(entry)
    zip_path, path = raw_dir / stored, raw_dir / entry["path"]
    zipped = store.get(zip_key(entry))
    if zipped is None:
        raise SystemExit(f"{entry['path']}: its zip is missing from the bucket")
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    zip_path.write_bytes(zipped)
    if file_digest(zip_path) != sha256:
        raise ClosedChecksumMismatch(f"{entry['path']}: the stored zip changed")
    if not entry.get("zip_path"):
        unpack(zip_path)
        return
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract(path.name, path.parent)
    if file_digest(path) != entry["sha256"]:
        raise ClosedChecksumMismatch(f"{entry['path']}: the file inside the stored zip changed")


def stored_zip(entry: dict) -> tuple[str, str]:
    """The zip stored for an entry and its checksum: FEC's zip, or a vote entry's own file."""
    if entry.get("zip_path"):
        return entry["zip_path"], entry["zip_sha256"]
    return entry["path"], entry["sha256"]


def zip_key(entry: dict) -> str:
    return f"closed/{stored_zip(entry)[1]}.zip"
