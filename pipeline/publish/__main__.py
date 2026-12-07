"""Publish a night's work to the bucket. Run from the repo root, in this order:

    python3 -m publish raw --store r2                       # prints the snapshot ID
    python3 -m publish archive --store r2 --snapshot ID     # prints {table: sha256}
    python3 -m publish screens --store r2 --snapshot ID --archive archive.json

FEC's closed cycles are stored once a month and restored every night:

    python3 -m publish closed --store r2                    # after fec.closed_cycles
    python3 -m publish restore-closed --store r2 2026       # before the build

--store r2 reads R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_BUCKET;
--store local:<dir> writes the same layout to a folder for a dry run.
"""

import argparse
import json
import logging
import os
import sys
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path

from model.published import PUBLISHED
from publish.canonical import file_digest, read_screens
from publish.closed import restore_closed, store_closed
from publish.snapshot import SNAPSHOT_ID, next_snapshot_id, plan, referenced_hashes
from publish.store import (
    JSON,
    LATEST,
    LocalStore,
    ObjectDiffers,
    ObjectStore,
    R2Store,
    publish_snapshot,
    snapshot_key,
)

R2_VARIABLES = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
PARQUET = "application/vnd.apache.parquet"


def open_store(spec: str) -> ObjectStore:
    if spec.startswith("local:"):
        return LocalStore(Path(spec.removeprefix("local:")))
    if spec != "r2":
        raise SystemExit(f"--store must be r2 or local:<dir>, not {spec}")
    missing = [name for name in R2_VARIABLES if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"--store r2 needs {', '.join(missing)} set")
    return R2Store(*(os.environ[name] for name in R2_VARIABLES))


def snapshot_ids(store: ObjectStore) -> set[str]:
    """IDs already used by a published snapshot or by a night's manifest."""
    keys = store.keys("snapshots/") | store.keys("manifests/")
    return {Path(key).stem for key in keys if key.endswith(".json")}


def publish_raw(store: ObjectStore, raw_dir: Path, snapshot_id: str | None) -> str:
    """Store each download once by checksum, then the night's manifest under its snapshot ID."""
    snapshot_id = snapshot_id or next_snapshot_id(datetime.now(UTC).date(), snapshot_ids(store))
    manifest = (raw_dir / "manifest.json").read_bytes()
    for entry in json.loads(manifest)["files"]:
        if entry.get("zip_path"):
            path, sha256 = raw_dir / entry["zip_path"], entry["zip_sha256"]
        else:
            path, sha256 = raw_dir / entry["path"], entry["sha256"]
        if file_digest(path) != sha256:
            raise SystemExit(f"{path} does not match its checksum in the manifest")
        written = store.put_file_once(
            f"raw/{sha256}{path.suffix}", path, sha256, "application/octet-stream"
        )
        logging.info(f"{entry['key']}: {'stored' if written else 'already stored'}")
    key = f"manifests/{snapshot_id}.json"
    if not store.put_once(key, manifest, JSON) and store.get(key) != manifest:
        raise ObjectDiffers(f"{key} already exists with another night's manifest")
    return snapshot_id


def publish_archive(store: ObjectStore, out_dir: Path, snapshot_id: str) -> dict[str, str]:
    archive = {}
    for table in PUBLISHED:
        path = out_dir / f"{table}.parquet"
        archive[table] = file_digest(path)
        store.put_file_once(f"archive/{snapshot_id}/{table}.parquet", path, archive[table], PARQUET)
    return archive


def previous_hashes(store: ObjectStore) -> frozenset[str]:
    latest = store.get(LATEST)
    if latest is None:
        return frozenset()
    root = store.get(snapshot_key(json.loads(latest)["snapshot"]))
    if root is None:
        raise SystemExit("latest.json names a snapshot the bucket doesn't have")

    def read_blob(hash_: str) -> bytes:
        blob = store.get(f"blobs/{hash_}.json")
        if blob is None:
            raise SystemExit(f"the latest snapshot points at a missing blob {hash_}")
        return blob

    return referenced_hashes(root, read_blob)


def publish_screens(
    store: ObjectStore, out_dir: Path, snapshot_id: str, archive: dict[str, str]
) -> None:
    if set(archive) != set(PUBLISHED):
        raise SystemExit("the archive list must name every published table")
    files = read_screens(out_dir)
    story = next((file for file in files if file.path == "story.json"), None)
    if story is None:
        raise SystemExit("no story.json among the screen files")
    filed_thru = json.loads(story.body)["filed_thru"]
    snapshot = plan(
        snapshot_id,
        files,
        date.fromisoformat(filed_thru) if filed_thru else None,
        archive,
        previous_hashes(store),
    )
    publish_snapshot(store, snapshot)
    kinds = Counter(file.path.split("/")[0].removesuffix(".json") for file in files)
    by_kind = ", ".join(f"{kind} {count:,}" for kind, count in sorted(kinds.items()))
    logging.info(
        f"snapshot {snapshot_id}: {len(files):,} files ({by_kind}), "
        f"{len(snapshot.blobs):,} new blobs"
    )


def snapshot_arg(value: str) -> str:
    if not SNAPSHOT_ID.fullmatch(value):
        raise argparse.ArgumentTypeError(
            f"{value} is not a snapshot ID like 2026-12-07 or 2026-12-07.2"
        )
    return value


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr
    )
    parser = argparse.ArgumentParser(
        prog="python3 -m publish", description=__doc__.split("\n\n")[0]
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("raw", "archive", "screens"):
        command = commands.add_parser(name)
        command.add_argument("--store", required=True, help="r2 or local:<dir>")
        command.add_argument("--snapshot", type=snapshot_arg, required=name != "raw")
    commands.choices["raw"].add_argument(
        "--raw-dir", type=Path, default=Path(os.environ.get("RECEIPTS_RAW_DIR", "pipeline/.raw"))
    )
    for name in ("archive", "screens"):
        commands.choices[name].add_argument(
            "--out-dir",
            type=Path,
            default=Path(os.environ.get("RECEIPTS_OUT_DIR", "pipeline/.build/published")),
        )
    commands.choices["screens"].add_argument("--archive", type=Path, required=True)
    for name in ("closed", "restore-closed"):
        command = commands.add_parser(name)
        command.add_argument("--store", required=True, help="r2 or local:<dir>")
        command.add_argument(
            "--raw-dir", type=Path, default=Path(os.environ.get("RECEIPTS_RAW_DIR", "pipeline/.raw"))
        )
    commands.choices["restore-closed"].add_argument("current_cycle", type=int)
    args = parser.parse_args(argv)
    store = open_store(args.store)
    if args.command == "closed":
        print(store_closed(store, args.raw_dir))
    elif args.command == "restore-closed":
        restore_closed(store, args.raw_dir, args.current_cycle)
    elif args.command == "raw":
        print(publish_raw(store, args.raw_dir, args.snapshot))
    elif args.command == "archive":
        print(json.dumps(publish_archive(store, args.out_dir, args.snapshot), sort_keys=True))
    else:
        archive = json.loads(args.archive.read_text())
        publish_screens(store, args.out_dir, args.snapshot, archive)


if __name__ == "__main__":
    main()
