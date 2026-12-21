"""Assemble generate.py's input from the built pipeline data.

    python3 -m explainers.produce pipeline/.build/receipts.duckdb --out bills.json

reads the swipe cards (rules' swipe_bills) joined to bill_details — the shape
generate.read_bills takes — and labels each bill's treatment the way
PLAIN_ENGLISH.md defines it. Only normal bills are generated in this slice;
the rest are written with their treatment named, so generate's plan says why
each one was skipped instead of the producer quietly dropping it.

Massive is by title and structure, per the design note: a package's title
says so (an omnibus, a consolidated appropriations act, a reconciliation
bill), or its CRS summary runs long enough to be a package's — H.R. 1's runs
about 158,000 characters; the longest ordinary summary in the bake-off's
gold set ran 3,600. The line is set between them, and a bill it catches
wrongly is only deferred to the massive slice, never rendered wrong.
"""

import argparse
import json
import logging
from pathlib import Path

MASSIVE_SUMMARY_CHARS = 15_000
TITLE_MARKERS = ("omnibus", "consolidated appropriations", "reconciliation")

QUERY = """
select swipe.card_kind, swipe.bill_key, details.title, details.short_title,
       details.summary_text
from swipe_bills as swipe
inner join bill_details as details using (bill_key)
order by swipe.rank
"""


def classify(card_kind: str, title: str, short_title: str | None, summary_text: str | None):
    """A bill's treatment and, when it is not normal, why not."""
    if card_kind == "amendment":
        return "amendment", "an amendment card; amendments are a later slice"
    if summary_text is None or not summary_text.strip():
        return "fallback", "no CRS summary; the fallback is a later slice"
    names = f"{title} {short_title or ''}".lower()
    for marker in TITLE_MARKERS:
        if marker in names:
            return "massive", f"its title marks it massive ({marker})"
    if len(summary_text) >= MASSIVE_SUMMARY_CHARS:
        return "massive", f"its summary runs {len(summary_text)} characters; a package by structure"
    return "normal", None


def assemble(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Rows from the query into generate's records, plus a note per skip."""
    records, notes, seen = [], [], set()
    for row in rows:
        if row["bill_key"] in seen:
            continue
        seen.add(row["bill_key"])
        treatment, reason = classify(
            row["card_kind"], row["title"], row["short_title"], row["summary_text"]
        )
        if reason is not None:
            notes.append(f"{row['bill_key']}: {reason}")
        records.append(
            {
                "bill_key": row["bill_key"],
                "title": row["title"],
                "short_title": row["short_title"],
                "summary_text": row["summary_text"] or "",
                "treatment": treatment,
            }
        )
    return records, notes


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(prog="explainers.produce")
    parser.add_argument("database", type=Path, help="the built receipts.duckdb")
    parser.add_argument("--out", type=Path, required=True, help="where bills.json goes")
    args = parser.parse_args(argv)
    import duckdb  # the pipeline's build dependency; tests use assemble() only

    connection = duckdb.connect(str(args.database), read_only=True)
    columns = [column[0] for column in connection.sql(QUERY).description]
    rows = [dict(zip(columns, row)) for row in connection.sql(QUERY).fetchall()]
    records, notes = assemble(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(records, indent=2) + "\n")
    for note in notes:
        logging.info(note)
    counts: dict[str, int] = {}
    for record in records:
        counts[record["treatment"]] = counts.get(record["treatment"], 0) + 1
    summary = ", ".join(f"{kind} {counts[kind]}" for kind in sorted(counts))
    logging.info("%d bills produced (%s)", len(records), summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
