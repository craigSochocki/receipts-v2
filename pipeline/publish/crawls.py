"""The campaign site crawls' own record, so the nightly build doesn't wait on them.

The crawls (campaign websites at FEC, live campaign pages, Internet Archive captures) took about 19 of the
nightly fetch's 23 minutes on Dec 15, 2026. They run in their own workflow an hour before the nightly
(Craig, Dec 15, 2026: "I want the nightly split"). Each crawl run stores its downloads by checksum, as a
night does, and its manifest under crawls/manifests/. The nightly puts the newest crawls back instead of
crawling, and the next crawl run picks up its pages from the same record.

    python3 -m publish crawls --store r2           # after a crawl run's fetch
    python3 -m publish restore-crawls --store r2   # before the nightly's fetch
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from fec.fetch_plan import CRAWLS
from publish.reuse import CRAWL_MANIFESTS, ids_in, is_packed, last_night, store_downloads
from publish.snapshot import next_snapshot_id
from publish.store import JSON, ObjectDiffers, ObjectStore
from votes.files import unpack


def store_crawls(store: ObjectStore, raw_dir: Path) -> str:
    """Store the crawls' downloads once by checksum, then their manifest. Returns the crawl run's ID."""
    manifest = json.loads((raw_dir / "manifest.json").read_text())
    entries = [entry for entry in manifest["files"] if entry["key"] in CRAWLS]
    if not entries:
        raise SystemExit("the manifest holds no site crawls to store")
    store_downloads(store, raw_dir, entries)
    crawl_id = next_snapshot_id(datetime.now(UTC).date(), ids_in(store, CRAWL_MANIFESTS))
    body = (json.dumps({**manifest, "files": entries}, indent=2) + "\n").encode()
    key = f"{CRAWL_MANIFESTS}{crawl_id}.json"
    if not store.put_once(key, body, JSON) and store.get(key) != body:
        raise ObjectDiffers(f"{key} already exists with another crawl run's manifest")
    return crawl_id


def restore_crawls(store: ObjectStore, raw_dir: Path) -> int:
    """Put the newest crawls back and start the night's manifest with them, so the fetch keeps them.

    Before the first crawl run, these are last night's crawls. Raises if there are none or a copy is gone,
    so the nightly can crawl itself instead. Returns how many saved files were put back.
    """
    night = last_night(store)
    entries = (
        []
        if night is None
        else [entry for entry in night.manifest["files"] if entry["key"] in CRAWLS]
    )
    if night is None or not entries:
        raise SystemExit("no site crawls in the bucket to restore")
    for entry in entries:
        if not night.restore(entry, raw_dir):
            raise SystemExit(f"{entry['key']}: the newest crawls can't be restored in full")
        if is_packed(entry):
            unpack(raw_dir / entry["path"])
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "manifest.json").write_text(json.dumps({"files": entries}, indent=2) + "\n")
    return sum(entry["rows"] for entry in entries)
