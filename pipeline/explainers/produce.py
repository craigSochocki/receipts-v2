"""Assemble generate.py's input from the built pipeline data.

    python3 -m explainers.produce pipeline/.build/receipts.duckdb --out bills.json

reads the swipe cards (rules' swipe_bills) joined to bill_details — the shape
generate.read_bills takes — and labels each bill's treatment the way
PLAIN_ENGLISH.md defines it. Normal and massive bills are generated; a bill
with no summary is the fallback treatment, and its record carries the
fallback source the design names next — the bill's own text, or the document
it acts on — when the built data has that text, under a label saying which
it is. The rest are written with their treatment named, so generate's plan
says why each one was skipped instead of the producer quietly dropping it.

The bill's own text reaches the build from GovInfo's BILLS bulk files
(stg_govinfo__bill_texts, the newest stage's printing per bill), and the
query above joins it in as bill_text; acted-on documents are still not
fetched, so a fallback record whose bill has no text in the build is
written with its source empty and generate's plan skips the bill with
the reason said. Assemble reads bill_text, then acted_on_text, off the
row, and nothing downstream changes when the second source arrives.

Massive is by title and structure, per the design note: a package's title
says so (an omnibus, a consolidated appropriations act, a reconciliation
bill), or its CRS summary runs long enough to be a package's — H.R. 1's runs
about 158,000 characters; the longest ordinary summary in the bake-off's
gold set ran 3,600. The line is set between them, and a bill it catches
wrongly is only deferred to the massive slice, never rendered wrong.

Amendment cards get their own records, from the amendment's item in the
parent bill's GovInfo Bill Status file: its official description (House) or
purpose (Senate), carried on the amendments table through the recorded vote
the item itself claims. An amendment whose item cannot be matched, or whose
item carries no text, gets no record; the skip is said per amendment.
"""

import argparse
import json
import logging
from pathlib import Path

MASSIVE_SUMMARY_CHARS = 15_000
TITLE_MARKERS = ("omnibus", "consolidated appropriations", "reconciliation")

QUERY = """
select swipe.card_kind, swipe.bill_key, details.title, details.short_title,
       details.summary_text, texts.bill_text
from swipe_bills as swipe
inner join bill_details as details using (bill_key)
left join stg_govinfo__bill_texts as texts
  on texts.congress = details.congress
 and texts.bill_type = details.bill_type
 and texts.bill_number = details.bill_number
order by swipe.rank
"""

AMENDMENTS_QUERY = """
select cards.bill_key, details.title, details.short_title,
       rolls.amendment_key, amendments.chamber as amendment_chamber,
       amendments.description, amendments.billstatus_purpose,
       amendments.billstatus_number
from swipe_bills as cards
left join roll_calls as rolls
    on rolls.chamber = case cards.roll_calls[1].chamber when 'H' then 'House' else 'Senate' end
    and rolls.congress = cards.roll_calls[1].congress
    and rolls.session = cards.roll_calls[1].session
    and rolls.roll_number = cards.roll_calls[1].roll_number
    and rolls.amendment_key is not null
left join amendments on amendments.amendment_key = rolls.amendment_key
inner join bill_details as details on details.bill_key = cards.bill_key
where cards.card_kind = 'amendment'
order by cards.rank
"""


def classify(card_kind: str, title: str, short_title: str | None, summary_text: str | None):
    """A bill's treatment and, when the skip is the classifier's own call, why.

    The fallback treatment carries no reason here: whether a no-summary bill
    is skipped depends on the fallback text its row carries, which only
    assemble sees.
    """
    if card_kind == "amendment":
        # The card itself is not a bill record; the amendment's own record,
        # assembled below from its Bill Status item, carries its rendering.
        return "amendment", None
    if summary_text is None or not summary_text.strip():
        return "fallback", None
    names = f"{title} {short_title or ''}".lower()
    for marker in TITLE_MARKERS:
        if marker in names:
            return "massive", f"its title marks it massive ({marker})"
    if len(summary_text) >= MASSIVE_SUMMARY_CHARS:
        return "massive", f"its summary runs {len(summary_text)} characters; a package by structure"
    return "normal", None


BILL_TEXT_LABEL = "bill text"
ACTED_ON_LABEL = "document it acts on"


def fallback_source(row: dict) -> tuple[str, str]:
    """A no-summary bill's fallback source, in the design's order: the bill's
    own text first, then the document it acts on, each under its label.

    The texts ride the row when the built data carries them; a row with
    neither gives an empty text, and the record is written anyway so the
    skip downstream is said per bill, never silent.
    """
    text = row.get("bill_text") or ""
    if text.strip():
        return text, BILL_TEXT_LABEL
    acted_on = row.get("acted_on_text") or ""
    if acted_on.strip():
        return acted_on, ACTED_ON_LABEL
    return "", "CRS summary"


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
        record = {
            "bill_key": row["bill_key"],
            "title": row["title"],
            "short_title": row["short_title"],
            "summary_text": row["summary_text"] or "",
            "treatment": treatment,
        }
        if treatment == "fallback":
            source_text, source_label = fallback_source(row)
            record["source_text"] = source_text
            record["source_label"] = source_label
            if not source_text:
                notes.append(
                    f"{row['bill_key']}: no CRS summary, and no fallback text "
                    "in the project's data"
                )
        elif reason is not None:
            notes.append(f"{row['bill_key']}: {reason}")
        records.append(record)
    return records, notes


DESCRIPTION_LABEL = "the amendment's official description"
PURPOSE_LABEL = "the amendment's official purpose"


def amendment_source(row: dict) -> tuple[str, str]:
    """An amendment's Bill Status text and the label naming it: the official
    description for a House amendment, the official purpose for a Senate one,
    whichever the matched item carries."""
    if row["amendment_chamber"] == "H":
        text, label = row.get("description"), DESCRIPTION_LABEL
        if not (text or "").strip():
            text, label = row.get("billstatus_purpose"), PURPOSE_LABEL
    else:
        text, label = row.get("billstatus_purpose"), PURPOSE_LABEL
        if not (text or "").strip():
            text, label = row.get("description"), DESCRIPTION_LABEL
    return (text or "").strip(), label


def assemble_amendments(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Amendment card rows into generate's records, plus a note per skip.

    A record is written only for an amendment whose Bill Status item matched
    through its recorded vote and carries text; the rest are said out loud.
    """
    records, notes, seen = [], [], set()
    for row in rows:
        key = row.get("amendment_key")
        if key is None:
            notes.append(f"{row['bill_key']}: its amendment vote names no amendment in the data")
            continue
        if key in seen:
            continue
        seen.add(key)
        if row.get("billstatus_number") is None:
            notes.append(f"{key}: no Bill Status item claims its recorded vote")
            continue
        source_text, source_label = amendment_source(row)
        if not source_text:
            notes.append(f"{key}: its Bill Status item carries no description or purpose")
            continue
        records.append(
            {
                "amendment_key": key,
                "bill_key": row["bill_key"],
                "title": row["title"],
                "short_title": row["short_title"],
                "summary_text": "",
                "treatment": "amendment",
                "designation": (
                    f"H.Amdt. {row['billstatus_number']}"
                    if row["amendment_chamber"] == "H"
                    else f"S.Amdt. {row['billstatus_number']}"
                ),
                "source_text": source_text,
                "source_label": source_label,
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
    amendment_columns = [column[0] for column in connection.sql(AMENDMENTS_QUERY).description]
    amendment_rows = [
        dict(zip(amendment_columns, row)) for row in connection.sql(AMENDMENTS_QUERY).fetchall()
    ]
    amendment_records, amendment_notes = assemble_amendments(amendment_rows)
    records += amendment_records
    notes += amendment_notes
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(records, indent=2) + "\n")
    for note in notes:
        logging.info(note)
    counts: dict[str, int] = {}
    for record in records:
        counts[record["treatment"]] = counts.get(record["treatment"], 0) + 1
    summary = ", ".join(f"{kind} {counts[kind]}" for kind in sorted(counts))
    logging.info("%d records produced (%s)", len(records), summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
