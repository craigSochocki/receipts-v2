"""Build the explainers screen file from tonight's bills and the generation run folder.

    python3 -m explainers.publish_screen bills.json --run RUN_DIR --out OUT_DIR

writes explainers_screen.parquet (one path/body row, explainers.json) into OUT_DIR, where
publish reads it with the dbt-built screens. This is the one screen dbt doesn't build: the
build runs before produce and collect, so tonight's renderings can't be in a dbt model
tonight (Craig's call, Dec 20, 2026: same-night explainers over the one-night lag).

An entry is published only when the cache holds a rendering of the bill's current source
text — the source hash must match, or the rendering is of a text the bill no longer has.
A bill the gates held gets a status-only entry; its failed text never reaches the file.
Bills not yet generated get no entry: an absent key already means "no rendering".
A fallback bill's current source is its fallback text (generate.record_source),
never its empty summary. Amendment records publish the same way into their own
map, amendment_entries, keyed by amendment_key: the cache slot and the held row
of an amendment live under its amdt- identity, and its current source is the
matched Bill Status description or purpose.
"""

import argparse
import json
import logging
from pathlib import Path

from explainers import batch, question
from explainers.generate import record_source, source_hash, subject_key
from explainers.state import CACHE, HELD

EDITS = Path(__file__).parent / "question_edits.json"


def edited(bill_key: str, current: str, edits: dict) -> dict:
    """The hand-written question and note for a bill, while its source is the one they were
    written for. They are laid over the entry here and never reach the cache, so deleting a
    row from question_edits.json brings the generated words back the next night."""
    row = edits.get(bill_key)
    if row is None or row["source_hash"] != current:
        return {}
    return {field: row[field] for field in question.FIELDS}


def build_screen(
    bills: list[dict], cache: dict, held: list[dict], edits: dict | None = None
) -> dict:
    """The explainers.json body for tonight's bills, from the run folder's cache and held rows."""
    edits = _read_json(EDITS, {}) if edits is None else edits
    held_hashes: dict[str, set[str]] = {}
    held_amendments: dict[str, set[str]] = {}
    for row in held:
        if row.get("amendment_key"):
            held_amendments.setdefault(row["amendment_key"], set()).add(
                row["item_id"].rsplit(":", 1)[-1]
            )
        else:
            held_hashes.setdefault(row["bill_key"], set()).add(row["item_id"].rsplit(":", 1)[-1])
    entries = {}
    amendment_entries = {}
    for bill in bills:
        if bill.get("amendment_key"):
            key = bill["amendment_key"]
            current = source_hash(record_source(bill)[0])
            cached = cache.get(subject_key(bill), {})
            if cached.get("source_hash") == current:
                amendment_entries[key] = {"status": "published", **cached["rendering"]}
            elif current[:8] in held_amendments.get(key, set()):
                amendment_entries[key] = {"status": "held", "source_hash": current}
            continue
        if bill.get("treatment", "normal") not in ("normal", "massive", "fallback"):
            continue
        key, current = bill["bill_key"], source_hash(record_source(bill)[0])
        cached = cache.get(key, {})
        if cached.get("source_hash") == current:
            # A rendering made before the card asked a question publishes with both null.
            entries[key] = {
                "status": "published",
                **dict.fromkeys(question.FIELDS),
                **cached["rendering"],
                **edited(key, current, edits),
            }
        elif current[:8] in held_hashes.get(key, set()):
            entries[key] = {"status": "held", "source_hash": current}
    return {
        "schema": "explainers/1",
        "filed_thru": None,
        "model": batch.MODEL,
        "entries": entries,
        "amendment_entries": amendment_entries,
    }


def _read_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(prog="explainers.publish_screen")
    parser.add_argument("bills", type=Path, help="the producer's bills.json for tonight")
    parser.add_argument("--run", type=Path, required=True, help="the generation run folder")
    parser.add_argument(
        "--out", type=Path, required=True, help="the folder the screen Parquet goes in"
    )
    args = parser.parse_args(argv)
    import duckdb  # the pipeline's build dependency; tests use build_screen() only

    screen = build_screen(
        _read_json(args.bills, []),
        _read_json(args.run / CACHE, {}),
        _read_json(args.run / HELD, []),
    )
    args.out.mkdir(parents=True, exist_ok=True)
    parquet = args.out / "explainers_screen.parquet"
    connection = duckdb.connect()
    connection.execute("create table screen (path varchar, body varchar)")
    connection.execute(
        "insert into screen values ('explainers.json', ?)", [json.dumps(screen, indent=2)]
    )
    connection.execute(f"copy screen to '{parquet}' (format parquet)")
    counts: dict[str, int] = {}
    for entry in screen["entries"].values():
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    summary = ", ".join(f"{kind} {counts[kind]}" for kind in sorted(counts)) or "no entries"
    logging.info("explainers screen: %s", summary)
    written = sum(
        entry.get("question") == row["question"]
        for key, row in _read_json(EDITS, {}).items()
        if (entry := screen["entries"].get(key))
    )
    logging.info("explainers screen: %d hand-written questions", written)
    amendment_counts: dict[str, int] = {}
    for entry in screen["amendment_entries"].values():
        amendment_counts[entry["status"]] = amendment_counts.get(entry["status"], 0) + 1
    amendment_summary = (
        ", ".join(f"{kind} {amendment_counts[kind]}" for kind in sorted(amendment_counts))
        or "no amendment entries"
    )
    logging.info("explainers screen, amendments: %s", amendment_summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
