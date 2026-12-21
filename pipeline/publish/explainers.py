"""The plain-English explainers' own record in the bucket, so their state survives the night.

Generation (explainers.generate) keeps everything it knows in one run folder: the rendering
cache, the spend ledger, the held proposals and the state of a submitted batch. The folder
starts empty each night, so without this record a batch submitted one night could never be
collected the next, and the $10-a-month cap would reset nightly. Like the crawls
(publish.crawls), the explainers keep their own record under their own prefix: one versioned
record per night, and latest.json naming the newest.

    python3 -m publish explainers --store r2 --snapshot ID   # after the plan step
    python3 -m publish restore-explainers --store r2          # before the produce step

Storing is not forgiving: a night whose state can't be stored fails, because a silently lost
batch-state.json orphans a paid batch and a lost ledger resets the cap. Restoring is not
either, beyond the first night: before the first stored night there is nothing to put back
and the run starts empty, but once a record exists a restore that fails fails the run —
starting empty would reset the cache, wipe the ledger the cap reads, orphan any batch in
flight and send the whole corpus again.
"""

import json
import logging
from pathlib import Path

from publish.store import JSON, ObjectDiffers, ObjectStore

EXPLAINERS = "explainers/"
LATEST = f"{EXPLAINERS}latest.json"
STATE_FILES = ("cache.json", "ledger.json", "held.json", "batch-state.json")


def store_explainers(store: ObjectStore, run_dir: Path, snapshot_id: str) -> str:
    """Store the run folder's state files as tonight's record and point latest.json at it."""
    files = {}
    for name in STATE_FILES:
        path = run_dir / name
        if path.exists():
            files[name] = json.loads(path.read_text())
    body = (json.dumps({"snapshot": snapshot_id, "files": files}, indent=2) + "\n").encode()
    key = f"{EXPLAINERS}nights/{snapshot_id}.json"
    if not store.put_once(key, body, JSON) and store.get(key) != body:
        raise ObjectDiffers(f"{key} already exists with another night's explainer state")
    store.put(LATEST, json.dumps({"night": snapshot_id}).encode(), JSON)
    return snapshot_id


def restore_explainers(store: ObjectStore, run_dir: Path) -> str | None:
    """Put the newest record's state files back into the run folder. Returns its night's ID.

    Before the first stored night there is no record: the run starts empty, and this says so
    and returns None. A latest.json naming a record the bucket doesn't have is corruption,
    not a first night, and raises.
    """
    latest = store.get(LATEST)
    if latest is None:
        logging.info("no explainer state in the bucket yet; the run starts empty")
        return None
    night = json.loads(latest)["night"]
    record = store.get(f"{EXPLAINERS}nights/{night}.json")
    if record is None:
        raise SystemExit(f"{LATEST} names night {night}, which the bucket doesn't have")
    files = json.loads(record)["files"]
    run_dir.mkdir(parents=True, exist_ok=True)
    for name, value in files.items():
        (run_dir / name).write_text(json.dumps(value, indent=2) + "\n")
    logging.info(f"explainer state put back from night {night}: {', '.join(sorted(files))}")
    return night
