"""Absorb the plain-English review queue: the D1 speed layer drains into the nightly.

    python3 -m explainers.queue apply --d1 cloudflare --run RUN_DIR --snapshot ID [--dry-run]
    python3 -m explainers.queue file  --d1 cloudflare --run RUN_DIR --snapshot ID --bills bills.json [--dry-run]

The review page's queue lives in D1 (site/functions/api/review/queue.ts): held renderings and
reader flags are filed there as items, and Craig's decisions ride the item rows. This module is
the nightly's half of that loop, run as two steps so a decision lands the same night it is
absorbed (design: receipts-cycle1-review-queue-design-v2.md, Craig's locks, Dec 21, 2026):

- apply, after the explainer state is restored and before produce: last night's proven
  applications are pruned from D1, then each waiting decision is applied to the run folder —
  an approved held or corrected rendering moves into cache.json, a reject with a reason
  becomes guidance in queue.json, a bare reject retires the (bill, source) or dismisses the
  flag, by origin. Every application also removes the item's held row: a decided row left in
  held.json would refile as a fresh item the next night and freeze its bill forever.
- file, after collect and before plan: tonight's held rows become queue items, the guidance
  they answer is spent, the readers' flags in explainer_flags are aggregated into at most one
  live item per (bill, source hash), and waiting items whose source has moved on are pruned.

A decision is deleted from D1 only by the next night's apply, once the state record that
carries its effect has been restored — so a night that dies between absorb and Store loses
nothing: the decision is still in D1, still decided, and is re-applied the next night.
Re-application is idempotent (cache writes are keyed, guidance and retirements are keyed
sets, held-row removal is by item id, and an already-stamped item writes no second set of
events). --dry-run reads D1 and the run folder and lists what would happen, writing nothing
to either; the nightly passes it on pull requests and dry runs, so real mutation happens
only on a real run.
"""

import argparse
import json
import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from explainers import question
from explainers.generate import empty_queue, record_source, source_hash
from explainers.state import CACHE, HELD, QUEUE
from publish.d1 import D1, open_d1

# The tables as site/functions/api/review/queue.ts creates them; the absorb creates them too,
# so whichever side runs first sets them up. They sit outside the nightly load's bookkeeping,
# like review_calls, so a load never drops or rewrites them.
SCHEMA = (
    (
        "CREATE TABLE IF NOT EXISTS explainer_queue_items ("
        "item_id TEXT PRIMARY KEY, kind TEXT NOT NULL, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, "
        "bill_title TEXT, bill_summary TEXT, reasoning TEXT, rendering TEXT, "
        "flag_count INTEGER NOT NULL DEFAULT 0, attempt INTEGER NOT NULL DEFAULT 0, "
        "status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'decided')), "
        "decision TEXT CHECK (decision IN ('approved', 'rejected')), decision_reason TEXT, "
        "first_filed_at TEXT NOT NULL, decided_at TEXT, absorbed_night TEXT)"
    ),
    (
        "CREATE TABLE IF NOT EXISTS explainer_flags ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, "
        "ip_hash TEXT NOT NULL, filed_at TEXT NOT NULL, absorbed_night TEXT)"
    ),
    (
        "CREATE TABLE IF NOT EXISTS explainer_queue_events ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL, item_kind TEXT NOT NULL, "
        "bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, event TEXT NOT NULL, reason TEXT, "
        "at TEXT NOT NULL, copied_at TEXT)"
    ),
)
FLAG_CAP_PER_HOUR = 5  # counted flags per reader per hour (derived rule R5)
EVENT_KEPT_DAYS = 7  # copied events are pruned this long after workflow 02 copies them
# A flag approved without a reason still sends the rendering back; the flag itself is the guidance.
FLAG_GUIDANCE = "readers flagged this rendering as wrong; re-check it against the source"
RENDERING_FIELDS = ("plain_english", "if_it_passes", "short_line")


def _now(now: datetime) -> str:
    """The queue's timestamps, in the review endpoint's format (UTC, milliseconds, Z)."""
    return now.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _read_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n")


def _query(d1: D1, sql: str, params: Sequence[object] = ()) -> list[dict]:
    """A read that treats a not-yet-created queue table as empty (the review_calls precedent)."""
    try:
        return d1.query(sql, params)
    except Exception as error:
        if "no such table" in str(error):
            return []
        raise


def _ensure_schema(d1: D1) -> None:
    for statement in SCHEMA:
        d1.execute(statement)


def _event(
    d1: D1, item: dict, event: str, reason: str | None, now: datetime, dry_run: bool
) -> None:
    logging.info(f"{item['item_id']}: {event}" + (f" — {reason}" if reason else ""))
    if dry_run:
        return
    d1.execute(
        "insert into explainer_queue_events"
        " (item_id, item_kind, bill_key, source_hash, event, reason, at) values (?, ?, ?, ?, ?, ?, ?)",
        [item["item_id"], item["kind"], item["bill_key"], item["source_hash"], event, reason, _now(now)],
    )


def _rendering(item: dict, held: list[dict]) -> dict | None:
    """The cache-ready rendering an approved item carries, or None when its words aren't one.

    A correction's stored text is already the full rendering route() produced; a held item's
    is the raw model answer, which lacks the source label — the item's held row carries it,
    so the record stays self-contained. Words that don't parse as a complete rendering
    can't publish: Craig approved words, and the approval becomes a logged no-op.
    """
    try:
        parsed = json.loads(item["rendering"] or "")
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    if any(not isinstance(parsed.get(field), str) or not parsed[field].strip() for field in RENDERING_FIELDS):
        return None
    rendering = {field: parsed[field] for field in RENDERING_FIELDS}
    # A massive rendering's pieces ride along when the stored text carries them
    # (a normal rendering's text carries main_pieces as null, which is not a
    # list and adds nothing). A pieces value that is not a list of real lines
    # is not the rendering Craig approved: the approval can't publish.
    pieces = parsed.get("main_pieces")
    if pieces is not None:
        if not isinstance(pieces, list) or any(
            not isinstance(piece, str) or not piece.strip() for piece in pieces
        ):
            return None
        rendering["main_pieces"] = pieces
    # A consequence headline rides along the same way, when the stored text
    # carries one: a headline that is not a real line is not the rendering
    # Craig approved.
    line = parsed.get("headline")
    if line is not None:
        if not isinstance(line, str) or not line.strip():
            return None
        rendering["headline"] = line
    # So do the card's question and note, together or not at all.
    asked = {field: parsed[field] for field in question.FIELDS if parsed.get(field) is not None}
    if asked:
        if len(asked) != len(question.FIELDS) or any(
            not isinstance(value, str) or not value.strip() for value in asked.values()
        ):
            return None
        rendering.update(asked)
    if item["kind"] == "correction":
        if parsed.get("source_hash") != item["source_hash"] or not parsed.get("source"):
            return None
        rendering["source"] = parsed["source"]
    else:
        row = next((row for row in held if row["item_id"] == item["item_id"]), None)
        if row is None or not row.get("source_label"):
            return None
        rendering["source"] = row["source_label"]
    rendering["source_hash"] = item["source_hash"]
    return rendering


def _set_guidance(queue: dict, item: dict, reason: str) -> None:
    """Record a send-back for the (bill, source), replacing any earlier word on the pair."""
    key = (item["bill_key"], item["source_hash"])
    queue["guidance"] = [
        row for row in queue["guidance"] if (row["bill_key"], row["source_hash"]) != key
    ]
    queue["dropped"] = [
        row for row in queue["dropped"] if (row["bill_key"], row["source_hash"]) != key
    ]
    attempts = queue.setdefault("attempts", {})
    queue["guidance"].append(
        {
            "item_id": item["item_id"],
            "bill_key": item["bill_key"],
            "source_hash": item["source_hash"],
            "reason": reason,
            "attempt": int(attempts.get(f"{item['bill_key']}:{item['source_hash']}", 0)) + 1,
        }
    )


def _set_dropped(queue: dict, item: dict) -> None:
    """Retire the (bill, source): no explainer until the source text changes."""
    key = (item["bill_key"], item["source_hash"])
    queue["guidance"] = [
        row for row in queue["guidance"] if (row["bill_key"], row["source_hash"]) != key
    ]
    queue["dropped"] = [
        row for row in queue["dropped"] if (row["bill_key"], row["source_hash"]) != key
    ]
    queue["dropped"].append({"bill_key": item["bill_key"], "source_hash": item["source_hash"]})


def _apply_one(
    d1: D1, item: dict, cache: dict, held: list[dict], queue: dict,
    snapshot: str, now: datetime, dry_run: bool,
) -> None:
    """Apply one decided item to the run folder, then stamp it absorbed in D1.

    An item already stamped was applied by a night whose Store never landed; its run-folder
    effects are redone (they were lost with that night's record) but its events are not
    written twice.
    """
    kind, decision = item["kind"], item["decision"]
    reason = (item["decision_reason"] or "").strip()
    # A correction of a flagged rendering is known by what stands in the cache: the published
    # rendering it would replace. A held item and its corrections have no cache entry.
    flag_origin = kind == "flag" or (
        kind == "correction"
        and cache.get(item["bill_key"], {}).get("source_hash") == item["source_hash"]
    )
    events: list[tuple[str, str | None]] = []
    if decision == "approved" and kind in ("held", "correction"):
        rendering = _rendering(item, held)
        cached = cache.get(item["bill_key"])
        if rendering is None:
            events.append(
                ("approved", "the words did not parse as a complete rendering; nothing published")
            )
        elif cached is not None and cached.get("source_hash") != item["source_hash"]:
            events.append(
                ("approved", "a newer rendering of this bill is already cached; not written over it")
            )
        else:
            cache[item["bill_key"]] = {"source_hash": item["source_hash"], "rendering": rendering}
            events = [("approved", reason or None), ("published", None)]
    elif decision == "approved" or reason:
        # A flag's approve and any reject-with-reason are the same act: send it back.
        guidance = reason or FLAG_GUIDANCE
        _set_guidance(queue, item, guidance)
        events = [(decision, reason or None), ("regenerating", guidance)]
    elif flag_origin:
        events = [("rejected", None), ("dismissed", None)]
    else:
        _set_dropped(queue, item)
        events = [("rejected", None), ("retired", None)]
    # Every application removes the item's held row, whatever the decision: a decided row
    # left behind would refile as a fresh waiting item and freeze its bill forever.
    held[:] = [row for row in held if row["item_id"] != item["item_id"]]
    if item["absorbed_night"] is None:
        for event, why in events:
            _event(d1, item, event, why, now, dry_run)
    if not dry_run:
        d1.execute(
            "update explainer_queue_items set absorbed_night = ? where item_id = ?",
            [snapshot, item["item_id"]],
        )


def apply_decisions(d1: D1, run: Path, snapshot: str, now: datetime, dry_run: bool) -> int:
    """The apply pass: prune what an earlier absorb proved, then apply waiting decisions."""
    queue = _read_json(run / QUEUE, empty_queue())
    cache = _read_json(run / CACHE, {})
    held = _read_json(run / HELD, [])
    applied = list(queue.get("applied_item_ids", []))
    if not dry_run:
        _ensure_schema(d1)
        # Prune the proven: an item in the restored record's applied ids has its effect in
        # the record being restored, so its D1 row has done its work. Flag rows stamped on
        # an earlier night are pruned on the same proof — their aggregation is the live
        # item (or the discard event) in D1, and tonight's stamp is the only one the file
        # pass hasn't made yet, so anything stamped and not tonight's is an earlier night's.
        if applied:
            marks = ", ".join("?" * len(applied))
            d1.execute(
                f"delete from explainer_queue_items where status = 'decided' and item_id in ({marks})",
                applied,
            )
        d1.execute(
            "delete from explainer_flags where absorbed_night is not null and absorbed_night <> ?",
            [snapshot],
        )
        cutoff = (now - timedelta(days=EVENT_KEPT_DAYS)).isoformat(timespec="seconds")
        d1.execute(
            "delete from explainer_queue_events where copied_at is not null and copied_at < ?",
            [cutoff],
        )
    decided = _query(
        d1, "select * from explainer_queue_items where status = 'decided' order by decided_at, item_id"
    )
    count = 0
    for item in decided:
        if item["item_id"] in applied:
            continue
        _apply_one(d1, item, cache, held, queue, snapshot, now, dry_run)
        applied.append(item["item_id"])
        count += 1
    logging.info(f"{count} queue decisions applied")
    if not dry_run:
        queue["applied_item_ids"] = applied
        _write_json(run / QUEUE, queue)
        _write_json(run / CACHE, cache)
        _write_json(run / HELD, held)
    return count


def _counted_flags(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split flag rows into counted and over-cap: at most FLAG_CAP_PER_HOUR counted per reader
    per rolling hour, so one reader's taps can't inflate a rendering's count."""
    counted, discarded = [], []
    recent: dict[str, list[datetime]] = {}
    for row in sorted(rows, key=lambda row: (row["filed_at"], row["id"])):
        at = datetime.fromisoformat(row["filed_at"])
        window = [t for t in recent.get(row["ip_hash"], []) if at - t < timedelta(hours=1)]
        if len(window) >= FLAG_CAP_PER_HOUR:
            discarded.append(row)
        else:
            counted.append(row)
            window.append(at)
        recent[row["ip_hash"]] = window
    return counted, discarded


def file_items(d1: D1, run: Path, bills_path: Path, snapshot: str, now: datetime, dry_run: bool) -> int:
    """The file pass: held rows become items, guidance is spent, flags aggregate, stale items go."""
    held = _read_json(run / HELD, [])
    queue = _read_json(run / QUEUE, empty_queue())
    cache = _read_json(run / CACHE, {})
    bills = _read_json(bills_path, [])
    # Amendment records name their parent bill as bill_key; their source is the
    # amendment's own text, so they stay out of the bill map or they would
    # overwrite the parent bill's hash with the amendment's.
    tonight = {
        bill["bill_key"]: source_hash(record_source(bill)[0])
        for bill in bills
        if not bill.get("amendment_key")
    }
    if not dry_run:
        _ensure_schema(d1)
    live = {row["item_id"]: row for row in _query(d1, "select * from explainer_queue_items")}

    # File the held rows. A row whose hash prefix no longer matches tonight's text for its
    # bill judges a text that no longer exists (or a bill that left tonight's set): it is
    # pruned from held.json with an event, and its item, if one waits, is pruned below.
    kept, filed = [], 0
    for row in held:
        if row.get("amendment_key"):
            # An amendment's held row is not filed: the queue is bill-keyed and
            # the row's hash is the amendment's text, not its parent bill's.
            # The row stays in held.json, where generate's plan reads it as
            # the amendment's freeze; amendment review is a later slice.
            kept.append(row)
            continue
        item_id = row["item_id"]
        parts = item_id.split(":")
        kind = "correction" if item_id.startswith("plain_english_fix:") else "held"
        digest = tonight.get(row["bill_key"])
        if digest is None or not digest.startswith(parts[2]):
            why = (
                "the bill is not among tonight's bills; the row is stale"
                if digest is None
                else "the source changed after the row was held; the row is stale"
            )
            # The row's own full hash is unknowable (it carries only the prefix in its
            # id), so the event names the bill and says why, with no hash claimed.
            stale = {"item_id": item_id, "kind": kind, "bill_key": row["bill_key"],
                     "source_hash": ""}
            _event(d1, stale, "pruned", why, now, dry_run)
            continue
        kept.append(row)
        if item_id in live:
            continue
        item = {
            "item_id": item_id, "kind": kind, "bill_key": row["bill_key"], "source_hash": digest,
            "bill_title": row.get("bill_title"), "bill_summary": row.get("bill_summary"),
            "reasoning": row.get("reasoning"), "rendering": row.get("exact_text"),
            "flag_count": 0, "attempt": int(parts[3]) if kind == "correction" else 0,
            "status": "waiting", "decision": None, "decision_reason": None,
            "first_filed_at": _now(now), "decided_at": None, "absorbed_night": None,
        }
        if not dry_run:
            d1.execute(
                "insert into explainer_queue_items (item_id, kind, bill_key, source_hash, bill_title,"
                " bill_summary, reasoning, rendering, flag_count, attempt, status, first_filed_at)"
                " values (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 'waiting', ?)",
                [item_id, kind, row["bill_key"], digest, item["bill_title"], item["bill_summary"],
                 item["reasoning"], item["rendering"], item["attempt"], item["first_filed_at"]],
            )
        live[item_id] = item
        _event(d1, item, "filed", None, now, dry_run)
        filed += 1

    # Spend guidance: a correction row for a guided (bill, source) is the guidance's answer —
    # it leaves queue.json, and the attempts record takes the correction's number.
    for row in kept:
        if not row["item_id"].startswith("plain_english_fix:"):
            continue
        key = (row["bill_key"], tonight[row["bill_key"]])
        if any((g["bill_key"], g["source_hash"]) == key for g in queue["guidance"]):
            queue["guidance"] = [
                g for g in queue["guidance"] if (g["bill_key"], g["source_hash"]) != key
            ]
            queue.setdefault("attempts", {})[f"{row['bill_key']}:{tonight[row['bill_key']]}"] = int(
                row["item_id"].split(":")[3]
            )

    # Aggregate the readers' flags: at most one live item per (bill, source hash). Flags
    # naming no published rendering at their hash name something never published or already
    # superseded, and are discarded with the discard in the event log.
    rows = _query(d1, "select * from explainer_flags where absorbed_night is null order by filed_at, id")
    counted, discarded = _counted_flags(rows)
    groups: dict[tuple[str, str], dict[str, int]] = {}
    for row in counted:
        groups.setdefault((row["bill_key"], row["source_hash"]), {"counted": 0, "discarded": 0})["counted"] += 1
    for row in discarded:
        groups.setdefault((row["bill_key"], row["source_hash"]), {"counted": 0, "discarded": 0})["discarded"] += 1
    for (bill_key, digest), tallies in sorted(groups.items()):
        flag_item = {
            "item_id": f"plain_english_flag:{bill_key}:{digest[:8]}", "kind": "flag",
            "bill_key": bill_key, "source_hash": digest,
        }
        if cache.get(bill_key, {}).get("source_hash") == digest:
            if tallies["counted"]:
                existing = next(
                    (item for item in live.values()
                     if (item["bill_key"], item["source_hash"]) == (bill_key, digest)),
                    None,
                )
                if existing is not None:
                    if not dry_run:
                        d1.execute(
                            "update explainer_queue_items set flag_count = flag_count + ? where item_id = ?",
                            [tallies["counted"], existing["item_id"]],
                        )
                    _event(d1, existing, "flag_filed", str(tallies["counted"]), now, dry_run)
                else:
                    item = {**flag_item, "bill_title": None, "bill_summary": None,
                            "reasoning": "Flagged by readers", "rendering": None,
                            "flag_count": tallies["counted"], "attempt": 0, "status": "waiting",
                            "decision": None, "decision_reason": None,
                            "first_filed_at": _now(now), "decided_at": None, "absorbed_night": None}
                    if not dry_run:
                        d1.execute(
                            "insert into explainer_queue_items (item_id, kind, bill_key, source_hash,"
                            " reasoning, flag_count, attempt, status, first_filed_at)"
                            " values (?, 'flag', ?, ?, 'Flagged by readers', ?, 0, 'waiting', ?)",
                            [item["item_id"], bill_key, digest, item["flag_count"], item["first_filed_at"]],
                        )
                    live[item["item_id"]] = item
                    _event(d1, item, "flag_filed", str(tallies["counted"]), now, dry_run)
        elif tallies["counted"]:
            _event(
                d1, flag_item, "pruned",
                f"{tallies['counted']} reader flags named no published rendering at that source; discarded",
                now, dry_run,
            )
        if tallies["discarded"]:
            _event(
                d1, flag_item, "pruned",
                f"{tallies['discarded']} reader flags past the {FLAG_CAP_PER_HOUR}-per-hour"
                " per-reader cap; discarded",
                now, dry_run,
            )
        if not dry_run:
            d1.execute(
                "update explainer_flags set absorbed_night = ?"
                " where bill_key = ? and source_hash = ? and absorbed_night is null",
                [snapshot, bill_key, digest],
            )

    # Prune the superseded: a waiting item whose source has moved on judges a text that no
    # longer exists. Decided items are the apply pass's business, never pruned here.
    pruned = 0
    for item in list(live.values()):
        if item["status"] != "waiting":
            continue
        digest = tonight.get(item["bill_key"])
        if digest is not None and digest == item["source_hash"]:
            continue
        why = (
            "the bill is not among tonight's bills"
            if digest is None
            else "the source changed; the item judged a text that no longer exists"
        )
        _event(d1, item, "pruned", why, now, dry_run)
        if not dry_run:
            d1.execute("delete from explainer_queue_items where item_id = ?", [item["item_id"]])
        pruned += 1

    logging.info(f"{filed} held rows filed, {pruned} waiting items pruned as superseded")
    if not dry_run:
        _write_json(run / HELD, kept)
        _write_json(run / QUEUE, queue)
    return filed


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=["apply", "file"])
    parser.add_argument("--d1", required=True, help="cloudflare, or sqlite:<path> for a local stand-in")
    parser.add_argument("--run", type=Path, required=True, help="the generation run folder")
    parser.add_argument("--snapshot", required=True, help="tonight's snapshot id, stamped on what absorb takes")
    parser.add_argument("--bills", type=Path, help="the producer's bills.json (file only)")
    parser.add_argument(
        "--dry-run", action="store_true", help="list what would be absorbed and write nothing"
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    d1 = open_d1(args.d1)
    now = datetime.now(UTC)
    if args.step == "apply":
        apply_decisions(d1, args.run, args.snapshot, now, args.dry_run)
    else:
        if args.bills is None:
            parser.error("file needs --bills")
        file_items(d1, args.run, args.bills, args.snapshot, now, args.dry_run)


if __name__ == "__main__":
    main()
