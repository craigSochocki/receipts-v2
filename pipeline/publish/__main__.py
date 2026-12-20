"""Publish a night's work to the bucket. Run from the repo root, in this order:

    python3 -m publish raw --store r2                       # prints the snapshot ID
    python3 -m publish archive --store r2 --snapshot ID     # prints {table: sha256}
    python3 -m publish screens --store r2 --snapshot ID --archive archive.json

After the publish, D1 is brought up to the snapshot for the ask box (changed rows only):

    python3 -m publish d1 --store r2 --snapshot ID --d1 cloudflare  # or --d1 sqlite:<file> for a dry run

--d1 cloudflare reads CLOUDFLARE_ACCOUNT_ID, D1_DATABASE_ID and CLOUDFLARE_API_TOKEN.

FEC's closed cycles are stored once a month and restored every night:

    python3 -m publish closed --store r2                    # after fec.closed_cycles
    python3 -m publish restore-closed --store r2 2026       # before the build

The plain-English explainers keep their generation state the same way, under explainers/:

    python3 -m publish explainers --store r2 --snapshot ID  # after the explainer plan step
    python3 -m publish restore-explainers --store r2        # before the explainer produce step

--store r2 reads R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY and R2_BUCKET;
--store local:<dir> writes the same layout to a folder for a dry run.
"""

import argparse
import json
import logging
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from model.published import PUBLISHED
from publish.canonical import checker_fingerprint, file_digest, read_screens
from publish.closed import restore_closed, store_closed
from publish.crawls import restore_crawls, store_crawls
from publish.d1 import DAILY_WRITE_BUDGET, load_from_store, open_d1
from publish.explainers import restore_explainers, store_explainers
from publish.reuse import restore_night, store_downloads
from publish.snapshot import (
    SNAPSHOT_ID,
    checked_files,
    next_snapshot_id,
    plan,
    referenced_hashes,
)
from publish.store import (
    JSON,
    LATEST,
    UPLOAD_WORKERS,
    ObjectDiffers,
    ObjectStore,
    open_store,
    publish_snapshot,
    snapshot_key,
)

PARQUET = "application/vnd.apache.parquet"


def snapshot_ids(store: ObjectStore) -> set[str]:
    """IDs already used by a published snapshot or by a night's manifest."""
    keys = store.keys("snapshots/") | store.keys("manifests/")
    return {Path(key).stem for key in keys if key.endswith(".json")}


def publish_raw(store: ObjectStore, raw_dir: Path, snapshot_id: str | None) -> str:
    """Store each download once by checksum, then the night's manifest under its snapshot ID."""
    snapshot_id = snapshot_id or next_snapshot_id(datetime.now(UTC).date(), snapshot_ids(store))
    manifest = (raw_dir / "manifest.json").read_bytes()
    store_downloads(store, raw_dir, json.loads(manifest)["files"])
    key = f"manifests/{snapshot_id}.json"
    if not store.put_once(key, manifest, JSON) and store.get(key) != manifest:
        raise ObjectDiffers(f"{key} already exists with another night's manifest")
    return snapshot_id


def archived_table(path: Path, work_dir: Path) -> Path:
    """The file the archive stores for one built table.

    dbt-duckdb writes an empty external model as a single all-null row, so the
    file still carries its schema; the model's own view hides that row from
    every query, so the build's checks never see it. The archive holds the true
    table, so a file holding only that row is stored empty instead.
    """
    connection = duckdb.connect()
    count = connection.execute("select count(*) from read_parquet(?)", [str(path)]).fetchone()
    if count is None or count[0] != 1:
        return path
    row = connection.execute("select * from read_parquet(?)", [str(path)]).fetchone()
    if row is None or any(value is not None for value in row):
        return path
    empty = work_dir / path.name
    connection.execute(
        "copy (select * from read_parquet(?) limit 0) to ? (format parquet)",
        [str(path), str(empty)],
    )
    return empty


def publish_archive(store: ObjectStore, out_dir: Path, snapshot_id: str) -> dict[str, str]:
    archive = {}
    with TemporaryDirectory() as work:
        for table in PUBLISHED:
            path = archived_table(out_dir / f"{table}.parquet", Path(work))
            archive[table] = file_digest(path)
            store.put_file_once(
                f"archive/{snapshot_id}/{table}.parquet", path, archive[table], PARQUET
            )
    return archive


@dataclass(frozen=True)
class PreviousSnapshot:
    hashes: frozenset[str]  # every blob it points at, so they aren't uploaded again
    checked: frozenset[tuple[str, str]]  # (path, hash) of files it checked with today's check


def previous_snapshot(store: ObjectStore, checked_with: str) -> PreviousSnapshot:
    latest = store.get(LATEST)
    if latest is None:
        return PreviousSnapshot(frozenset(), frozenset())
    root = store.get(snapshot_key(json.loads(latest)["snapshot"]))
    if root is None:
        raise SystemExit("latest.json names a snapshot the bucket doesn't have")

    def read_blob(hash_: str) -> bytes:
        blob = store.get(f"blobs/{hash_}.json")
        if blob is None:
            raise SystemExit(f"the latest snapshot points at a missing blob {hash_}")
        return blob

    shard_hashes = sorted(set(json.loads(root)["shards"].values()))
    # A root points at thousands of shards; one read at a time takes minutes.
    with ThreadPoolExecutor(max_workers=UPLOAD_WORKERS) as pool:
        shards = dict(zip(shard_hashes, pool.map(read_blob, shard_hashes), strict=True))
    return PreviousSnapshot(
        referenced_hashes(root, shards.__getitem__), checked_files(root, shards, checked_with)
    )


def publish_screens(
    store: ObjectStore,
    out_dir: Path,
    snapshot_id: str,
    archive: dict[str, str],
    previous_store: ObjectStore | None = None,
) -> None:
    """Publish the screen files as a snapshot in store.

    previous_store, when given, is read for the latest snapshot in place of store and never
    written to. A dry run uses it to skip rechecking and copying what the real bucket holds.
    """
    if set(archive) != set(PUBLISHED):
        raise SystemExit("the archive list must name every published table")
    started = time.monotonic()
    checked_with = checker_fingerprint()
    previous = previous_snapshot(previous_store or store, checked_with)
    logging.info(f"read the latest snapshot's index in {time.monotonic() - started:.0f}s")
    started = time.monotonic()
    files = read_screens(out_dir, previous.checked)
    logging.info(f"read the screen files in {time.monotonic() - started:.0f}s")
    story = next((file for file in files if file.path == "story.json"), None)
    if story is None:
        raise SystemExit("no story.json among the screen files")
    filed_thru = json.loads(story.body)["filed_thru"]
    snapshot = plan(
        snapshot_id,
        files,
        date.fromisoformat(filed_thru) if filed_thru else None,
        archive,
        previous.hashes,
        checked_with,
    )
    started = time.monotonic()
    publish_snapshot(store, snapshot)
    logging.info(f"uploaded in {time.monotonic() - started:.0f}s")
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
    commands.choices["screens"].add_argument(
        "--previous-store",
        help="r2 or local:<dir> to read the latest snapshot from, never written; for dry runs",
    )
    d1 = commands.add_parser("d1")
    d1.add_argument("--store", required=True, help="r2 or local:<dir>, read only")
    d1.add_argument("--snapshot", type=snapshot_arg, required=True)
    d1.add_argument("--d1", required=True, help="cloudflare or sqlite:<file>")
    d1.add_argument("--budget", type=int, default=DAILY_WRITE_BUDGET, help="rows to write at most")
    for name in ("closed", "restore-closed", "restore-night", "crawls", "restore-crawls"):
        command = commands.add_parser(name)
        command.add_argument("--store", required=True, help="r2 or local:<dir>")
        command.add_argument(
            "--raw-dir", type=Path, default=Path(os.environ.get("RECEIPTS_RAW_DIR", "pipeline/.raw"))
        )
    commands.choices["restore-closed"].add_argument("current_cycle", type=int)
    for name in ("explainers", "restore-explainers"):
        command = commands.add_parser(name)
        command.add_argument("--store", required=True, help="r2 or local:<dir>")
        command.add_argument(
            "--run-dir",
            type=Path,
            default=Path(
                os.environ.get("RECEIPTS_EXPLAINERS_DIR", "pipeline/.build/explainers/run")
            ),
        )
    commands.choices["explainers"].add_argument(
        "--snapshot", type=snapshot_arg, required=True
    )
    args = parser.parse_args(argv)
    store = open_store(args.store)
    if args.command == "closed":
        print(store_closed(store, args.raw_dir))
    elif args.command == "restore-closed":
        restore_closed(store, args.raw_dir, args.current_cycle)
    elif args.command == "restore-night":
        print(restore_night(store, args.raw_dir))
    elif args.command == "crawls":
        print(store_crawls(store, args.raw_dir))
    elif args.command == "restore-crawls":
        print(restore_crawls(store, args.raw_dir))
    elif args.command == "explainers":
        print(store_explainers(store, args.run_dir, args.snapshot))
    elif args.command == "restore-explainers":
        print(restore_explainers(store, args.run_dir))
    elif args.command == "d1":
        load_from_store(store, open_d1(args.d1), args.snapshot, args.budget, datetime.now(UTC).date())
    elif args.command == "raw":
        print(publish_raw(store, args.raw_dir, args.snapshot))
    elif args.command == "archive":
        print(json.dumps(publish_archive(store, args.out_dir, args.snapshot), sort_keys=True))
    else:
        archive = json.loads(args.archive.read_text())
        previous_store = open_store(args.previous_store) if args.previous_store else None
        publish_screens(store, args.out_dir, args.snapshot, archive, previous_store)


if __name__ == "__main__":
    main()
