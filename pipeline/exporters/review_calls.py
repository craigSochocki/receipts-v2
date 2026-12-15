"""Copy the review queue's saved calls from D1 into rules/seeds/review_decisions.csv.

Run by the review-calls workflow before the nightly, so the record of every call stays in the repo:

    python3 -m exporters.review_calls copy --d1 cloudflare [--dry-run]
    python3 -m exporters.review_calls mark --d1 cloudflare     # after the commit is pushed

The review page (site/functions/api/review/calls.ts) saves each call to D1's review_calls table.
`copy` writes the calls not yet copied into the seed, newest call per proposal winning, and lists
their ids in a file; `mark` stamps those ids copied once the commit is safely pushed. A call is
copied only after its undo window has closed. Running `copy` twice changes nothing the second time.
"""

import argparse
import csv
import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from publish.d1 import D1, open_d1

SEED = Path(__file__).resolve().parents[2] / "rules" / "seeds" / "review_decisions.csv"
IDS_FILE = Path(__file__).resolve().parents[1] / ".build" / "review_call_ids.txt"
COLUMNS = [
    "item_id", "item_kind", "proposed_bill_key", "proposed_side", "match_type", "decision", "reason",
    "decided_on",
]
UNDO_WINDOW = timedelta(seconds=60)  # longer than the page's and the server's undo window


def uncopied_calls(d1: D1, now: datetime) -> list[dict]:
    """Calls saved before the undo window closed and not yet in the repo. No table yet means no calls."""
    settled = (now - UNDO_WINDOW).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    sql = (
        f"select id, {', '.join(COLUMNS)} from review_calls"
        " where copied_at is null and decided_at <= ? order by id"
    )
    try:
        return d1.query(sql, [settled])
    except Exception as error:
        if "no such table" in str(error):
            return []
        raise


def proposal(row: dict) -> tuple[str, ...]:
    return tuple(row[name] or "" for name in ("item_id", "proposed_bill_key", "proposed_side", "match_type"))


def merged(seed_rows: list[dict], calls: list[dict]) -> list[dict]:
    """The seed with each call added, replacing an earlier row for the same proposal."""
    rows = {proposal(row): row for row in seed_rows}
    for call in calls:
        rows[proposal(call)] = {name: call[name] or "" for name in COLUMNS}
    return list(rows.values())


def read_seed(path: Path) -> list[dict]:
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write_seed(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def copy(d1: D1, seed: Path, ids_file: Path, now: datetime, dry_run: bool) -> int:
    calls = uncopied_calls(d1, now)
    for call in calls:
        logging.info(f"call {call['id']}: {call['decision']} {call['item_id']} on {call['decided_on']}")
    logging.info(f"{len(calls)} saved calls to copy into {seed.name}")
    if dry_run or not calls:
        return len(calls)
    write_seed(seed, merged(read_seed(seed), calls))
    ids_file.parent.mkdir(parents=True, exist_ok=True)
    ids_file.write_text("".join(f"{call['id']}\n" for call in calls))
    return len(calls)


def mark(d1: D1, ids_file: Path, now: datetime) -> int:
    if not ids_file.exists():
        return 0
    ids = [int(line) for line in ids_file.read_text().split()]
    stamp = now.isoformat(timespec="seconds")
    for start in range(0, len(ids), 50):
        chunk = ids[start : start + 50]
        d1.execute(
            f"update review_calls set copied_at = ? where id in ({', '.join('?' * len(chunk))})", [stamp, *chunk]
        )
    logging.info(f"{len(ids)} calls marked copied")
    return len(ids)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["copy", "mark"])
    parser.add_argument("--d1", required=True, help="cloudflare, or sqlite:<path> for a local stand-in")
    parser.add_argument("--dry-run", action="store_true", help="list the calls to copy and write nothing")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    d1 = open_d1(args.d1)
    now = datetime.now(UTC)
    if args.step == "copy":
        copy(d1, SEED, IDS_FILE, now, args.dry_run)
    else:
        mark(d1, IDS_FILE, now)


if __name__ == "__main__":
    main()
