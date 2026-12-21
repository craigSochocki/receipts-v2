"""Copy the explainer queue's event log from D1 into rules/queue/record.csv.

Run by the review-calls workflow before the nightly, alongside the review calls copy, so the
queue's history stays in the repo (design: receipts-cycle1-review-queue-design-v2.md):

    python3 -m exporters.explainer_queue copy --d1 cloudflare [--dry-run]
    python3 -m exporters.explainer_queue mark --d1 cloudflare     # after the commit is pushed

The nightly's absorb (explainers/queue.py) appends one row to D1's explainer_queue_events for
everything the queue does — filed, decided, published, pruned. `copy` appends the events not yet
in the record and lists their ids in a file; `mark` stamps those ids copied once the commit is
safely pushed. The record is append-only history, so the merge dedupes on the whole row: if a
run dies after the commit lands but before `mark`, the next run finds the same events still
uncopied, sees their rows already in the record, and writes only the ids file — the events are
marked, never recorded twice. An event is copied once it is a minute old, the review calls'
settled window, so a copy never races the absorb that is writing it.

The record lives under rules/queue/, not rules/seeds/: everything in rules/seeds/ enrolls as a
dbt seed, and this file is pipeline-consumed history, not a dbt input.
"""

import argparse
import csv
import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from publish.d1 import D1, open_d1

RECORD = Path(__file__).resolve().parents[2] / "rules" / "queue" / "record.csv"
IDS_FILE = Path(__file__).resolve().parents[1] / ".build" / "explainer_queue_event_ids.txt"
COLUMNS = ["absorbed_on", "item_id", "item_kind", "bill_key", "source_hash", "event", "reason"]
SETTLED = timedelta(seconds=60)  # the review calls' window: a copy never races the absorb writing


def uncopied_events(d1: D1, now: datetime) -> list[dict]:
    """Events settled and not yet in the repo. No table yet means no events."""
    settled = (now - SETTLED).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    sql = (
        "select id, at, item_id, item_kind, bill_key, source_hash, event, reason"
        " from explainer_queue_events where copied_at is null and at <= ? order by id"
    )
    try:
        return d1.query(sql, [settled])
    except Exception as error:
        if "no such table" in str(error):
            return []
        raise


def record_row(event: dict) -> dict:
    """An event as its record row: absorbed_on is the moment the absorb wrote it."""
    return {
        "absorbed_on": event["at"],
        "item_id": event["item_id"],
        "item_kind": event["item_kind"],
        "bill_key": event["bill_key"],
        "source_hash": event["source_hash"],
        "event": event["event"],
        "reason": event["reason"] or "",
    }


def merged(record_rows: list[dict], events: list[dict]) -> list[dict]:
    """The record with each event appended once; a row already present is not added again."""
    rows = list(record_rows)
    present = {tuple(row[name] for name in COLUMNS) for row in rows}
    for event in events:
        row = record_row(event)
        key = tuple(row[name] for name in COLUMNS)
        if key not in present:
            present.add(key)
            rows.append(row)
    return rows


def read_record(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write_record(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def copy(d1: D1, record: Path, ids_file: Path, now: datetime, dry_run: bool) -> int:
    events = uncopied_events(d1, now)
    for event in events:
        logging.info(f"event {event['id']}: {event['event']} {event['item_id']} on {event['at']}")
    logging.info(f"{len(events)} queue events to copy into {record.name}")
    if dry_run or not events:
        return len(events)
    write_record(record, merged(read_record(record), events))
    ids_file.parent.mkdir(parents=True, exist_ok=True)
    ids_file.write_text("".join(f"{event['id']}\n" for event in events))
    return len(events)


def mark(d1: D1, ids_file: Path, now: datetime) -> int:
    if not ids_file.exists():
        return 0
    ids = [int(line) for line in ids_file.read_text().split()]
    stamp = now.isoformat(timespec="seconds")
    for start in range(0, len(ids), 50):
        chunk = ids[start : start + 50]
        d1.execute(
            f"update explainer_queue_events set copied_at = ? where id in ({', '.join('?' * len(chunk))})",
            [stamp, *chunk],
        )
    logging.info(f"{len(ids)} events marked copied")
    return len(ids)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["copy", "mark"])
    parser.add_argument("--d1", required=True, help="cloudflare, or sqlite:<path> for a local stand-in")
    parser.add_argument("--dry-run", action="store_true", help="list the events to copy and write nothing")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    d1 = open_d1(args.d1)
    now = datetime.now(UTC)
    if args.step == "copy":
        copy(d1, RECORD, IDS_FILE, now, args.dry_run)
    else:
        mark(d1, IDS_FILE, now)


if __name__ == "__main__":
    main()
