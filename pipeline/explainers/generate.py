"""Make the plain-English explainers: plan, batch, gate, publish or hold.

To plan a batch by hand:

    python3 -m explainers.generate bills.json --out DIR

reads the bills to explain (bill_key, title, short_title, summary_text — the
shape bill_details publishes), and writes the batch file a run would send,
without sending it. Live spend needs both --submit and the OPENAI_API_KEY
variable, and a second run with --collect once the batch finishes:

    python3 -m explainers.generate bills.json --out DIR --submit
    python3 -m explainers.generate bills.json --out DIR --collect

Craig's calls, Dec 19, 2026: a rendering is cached under its bill key plus a
hash of the exact source text and regenerates only when that text changes;
spend is capped at $10 a month, hard stop, read from a ledger the collect
step keeps; a rendering that fails the gates is held unpublished and written
as a review-queue proposal row (held.json), which the nightly's absorb steps
file into the review queue (explainers.queue). The queue talks back through
queue.json in the same run folder: a bill Craig sent back is regenerated with
his reason appended to its prompt (the prompt template itself never changes),
a bill he retired is skipped until its source changes, and a bill with a held
row is frozen — it waits for his call instead of being retried nightly. Normal
and massive bills are explained (the massive shape is the main-pieces list in
PLAIN_ENGLISH.md), and fallback bills — the ones CRS has not summarized —
from the fallback text their record carries (the bill's own text, or the
document it acts on, under that label); another treatment in the input is
skipped and said so, never rendered as if it were normal. Amendment records
— an amendment whose GovInfo Bill Status item matched through its recorded
vote — are explained from that item's official description or purpose,
under its label, in the amendment shape (what it changes, no if-it-passes);
an amendment's identity in the cache, the batch and its held rows is
amdt-<amendment key>, so it never collides with its parent bill's key.
"""

import argparse
import json
import logging
import os
import sys
import urllib.request
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path

from explainers import batch, gates, headline, question
from explainers.prompt import Bill, build_prompt
from explainers.state import BATCH_STATE, CACHE, HELD, LEDGER, QUEUE

CAP_MICRODOLLARS = 10 * 1_000_000  # $10 a month, hard stop
# Batch prices are half the model's list price ($8 in / $40 out per million
# tokens, Dec 2026): $4 in / $20 out. Costs are kept in microdollars so the
# ledger's arithmetic stays in integers.
INPUT_MICRO_PER_TOKEN = 4
OUTPUT_MICRO_PER_TOKEN = 20
ESTIMATED_OUTPUT_TOKENS = 2000  # per request, for the pre-submit estimate only


def source_hash(source_text: str) -> str:
    return sha256(source_text.encode()).hexdigest()


def record_source(record: dict) -> tuple[str, str]:
    """A bills.json record's rendering source: the text a rendering is made
    from, and the label that names it.

    An ordinary record renders from its CRS summary. A fallback record — a
    bill CRS has not summarized — carries the fallback text the producer
    found as source_text, with source_label naming which fallback it is
    (the bill's own text, or the document it acts on); its summary_text is
    empty, so the fallback text is the only honest thing to hash, cache and
    label the rendering by. Every reader of bills.json goes through here,
    so the hash one step stamps is the hash the next step checks.
    """
    text = record.get("source_text")
    if text is None:
        text = record.get("summary_text", "")
    return text, record.get("source_label", "CRS summary")


def cost_microdollars(input_tokens: int, output_tokens: int) -> int:
    return int(input_tokens * INPUT_MICRO_PER_TOKEN + output_tokens * OUTPUT_MICRO_PER_TOKEN)


def estimate_microdollars(prompts: dict[str, str]) -> int:
    """A batch's estimated cost: input tokens at the bake-off's 4 chars per
    token, plus a fixed output allowance per request."""
    input_tokens = sum(len(prompt) // 4 for prompt in prompts.values())
    return cost_microdollars(input_tokens, ESTIMATED_OUTPUT_TOKENS * len(prompts))


@dataclass(frozen=True)
class Held:
    """A rendering that may not publish, shaped as a review_proposals row."""

    row: dict


def subject_key(record: dict) -> str:
    """A record's identity in the cache, the batch and the held rows: the bill
    key, or amdt-<amendment key> for an amendment record, so an amendment and
    its parent bill never share a slot."""
    if record.get("amendment_key"):
        return f"amdt-{record['amendment_key']}"
    return record["bill_key"]


def read_bills(path: Path) -> list[Bill]:
    records = json.loads(path.read_text())
    bills = {}
    for record in records:
        source_text, source_label = record_source(record)
        bill = Bill(
            bill_key=subject_key(record),
            title=record["title"],
            short_title=record.get("short_title"),
            source_text=source_text,
            treatment=record.get("treatment", "normal"),
            source_label=source_label,
            amendment_key=record.get("amendment_key", ""),
            parent_bill_key=record["bill_key"] if record.get("amendment_key") else "",
            designation=record.get("designation", ""),
        )
        bills[bill.bill_key] = bill
    return list(bills.values())


def empty_queue() -> dict:
    """The queue state of a run the absorb steps have never written for."""
    return {"guidance": [], "dropped": [], "attempts": {}, "applied_item_ids": []}


def missing_fields(bill: Bill, rendering: dict) -> list[str]:
    """The card fields a cached rendering was made too early to carry."""
    if bill.amendment_key:
        return []
    lacks = []
    if headline.eligible(bill.title, bill.short_title) and "headline" not in rendering:
        lacks.append("headline")
    if question.missing(rendering):
        lacks.append("question")
    return lacks


def within_cap(prompts: dict[str, str], optional: set[str], left: int) -> dict[str, str]:
    """The prompts this month's money covers: every one that isn't optional, then
    the optional ones in order while they fit. A cached bill waiting for a new
    field already has words on its card, so it waits rather than stopping the
    night; a batch over the cap without them still stops, as it always has."""
    kept = {key: prompt for key, prompt in prompts.items() if key not in optional}
    spent = estimate_microdollars(kept)
    for key in (key for key in prompts if key in optional):
        cost = estimate_microdollars({key: prompts[key]})
        if spent + cost <= left:
            kept[key] = prompts[key]
            spent += cost
    return kept


def plan(
    bills: list[Bill], cache: dict, queue: dict | None = None, held: list | None = None
) -> tuple[list[Bill], list[str]]:
    """Split the input into bills to generate and notes on the rest.

    The review queue's word comes first, per (bill, source hash): a retired
    pair is skipped until the source changes; a guided pair is sent again even
    if cached or held, because Craig sent it back; a pair with a held row is
    frozen — it waits in the queue instead of being retried nightly. The held
    rows are the freeze (absorb files them into the queue the same night), so
    plan needs no D1 read and a D1 outage cannot unfreeze the corpus.
    """
    queue = queue if queue is not None else empty_queue()
    dropped = {(row["bill_key"], row["source_hash"]) for row in queue.get("dropped", [])}
    guided = {(row["bill_key"], row["source_hash"]) for row in queue.get("guidance", [])}
    frozen = set()
    for row in held or []:
        parts = row["item_id"].split(":")
        if len(parts) >= 3:
            frozen.add((parts[1], parts[2]))
    todo, notes = [], []
    for bill in bills:
        if not bill.amendment_key and bill.treatment not in ("normal", "massive", "fallback"):
            notes.append(f"{bill.bill_key}: treatment {bill.treatment} is a later slice, skipped")
        elif not bill.source_text.strip():
            if bill.amendment_key:
                notes.append(
                    f"{bill.bill_key}: no matched Bill Status description or purpose; skipped"
                )
            elif bill.treatment == "fallback":
                notes.append(
                    f"{bill.bill_key}: no CRS summary, and no fallback text "
                    "in the project's data; skipped"
                )
            else:
                notes.append(f"{bill.bill_key}: no CRS summary; skipped")
        else:
            digest = source_hash(bill.source_text)
            if (bill.bill_key, digest) in dropped:
                notes.append(f"{bill.bill_key}: retired in the review queue, skipped")
            elif (bill.bill_key, digest) in guided:
                todo.append(bill)
                notes.append(f"{bill.bill_key}: sent back by the reviewer; regenerating with their guidance")
            elif (bill.bill_key, digest[:8]) in frozen:
                notes.append(f"{bill.bill_key}: waiting in the review queue, skipped")
            elif cache.get(bill.bill_key, {}).get("source_hash") == digest:
                lacks = missing_fields(bill, cache[bill.bill_key]["rendering"])
                if lacks:
                    # The source is unchanged but the cached rendering predates
                    # a field the card now shows: it is asked for once, and
                    # joins the cached words (backfill).
                    todo.append(bill)
                    notes.append(f"{bill.bill_key}: cached rendering has no {' or '.join(lacks)}; asking for it")
                else:
                    notes.append(f"{bill.bill_key}: cached, source unchanged")
            else:
                todo.append(bill)
    return todo, notes


def route(
    bill: Bill, answer: batch.Answer, today: date
) -> tuple[dict | None, Held | None, str | None]:
    """One answer's fate: (published, held, note) — exactly one is not None."""
    if answer.error is not None:
        return None, _held(bill, answer.error, "", today), None
    try:
        rendering = json.loads(answer.text or "")
    except ValueError:
        return None, _held(bill, "output was not valid JSON", answer.text or "", today), None
    if isinstance(rendering, dict) and rendering.get("plain_english") == gates.NOT_AVAILABLE:
        return None, None, f"{bill.bill_key}: the model found too little to explain; no rendering"
    if bill.amendment_key:
        if isinstance(rendering, dict) and rendering.get("plain_english") == gates.NOT_AVAILABLE_AMENDMENT:
            return None, None, f"{bill.bill_key}: the model found too little to explain; no rendering"
        failures = gates.check_amendment(rendering, bill.source_text)
        if failures:
            return None, _held(bill, "; ".join(failures), answer.text or "", today), None
        return (
            {
                "plain_english": rendering["plain_english"],
                "short_line": rendering["short_line"],
                "source": bill.source_label,
                "source_hash": source_hash(bill.source_text),
            },
            None,
            None,
        )
    if bill.treatment == "massive":
        failures = gates.check_massive(rendering, bill.source_text)
    else:
        failures = gates.check(rendering, bill.source_text)
    if failures:
        return None, _held(bill, "; ".join(failures), answer.text or "", today), None
    published = {
        "plain_english": rendering["plain_english"],
        "if_it_passes": rendering["if_it_passes"],
        "short_line": rendering["short_line"],
        "source": bill.source_label,
        "source_hash": source_hash(bill.source_text),
    }
    if headline.eligible(bill.title, bill.short_title):
        # The headline is part of the rendering: an eligible bill whose
        # headline is missing or fails its gates holds the whole rendering
        # for the review queue, never a headline-less entry the site would
        # headline with the raw formula title by accident of timing.
        failures = headline.check_headline(rendering.get("headline"), bill.source_text)
        if failures:
            return None, _held(bill, "; ".join(failures), answer.text or "", today), None
        published["headline"] = rendering["headline"].strip()
    if any(field in rendering for field in question.FIELDS):
        # An answer to a batch sent before the card asked a question has neither
        # field: it publishes as it is, and the next plan asks for them.
        failures = question.check_question(rendering, bill.source_text)
        if failures:
            return None, _held(bill, "; ".join(failures), answer.text or "", today), None
        published.update({field: rendering[field].strip() for field in question.FIELDS})
    if bill.treatment == "massive":
        # The pieces ride along only on a massive rendering: a normal entry's
        # shape is the one the first 213 published with, and it does not move.
        published["main_pieces"] = rendering["main_pieces"]
    return published, None, None


def backfill(
    bill: Bill, answer: batch.Answer, cached: dict, today: date
) -> tuple[dict | None, Held | None, str | None]:
    """route, for a bill whose published words stand and only lack a card field.

    Only the missing fields are taken from the answer. The rest of the cached
    rendering stays word for word, so a correction Craig approved is never
    written over by a fresh answer that didn't have his guidance.
    """
    if answer.error is not None:
        return None, None, f"{bill.bill_key}: {answer.error}; its cached rendering stands"
    try:
        rendering = json.loads(answer.text or "")
    except ValueError:
        rendering = None
    if not isinstance(rendering, dict) or question.missing(rendering):
        return None, None, f"{bill.bill_key}: no question in the answer; its cached rendering stands"
    lacks = missing_fields(bill, cached)
    failures: list[str] = []
    added: dict[str, str] = {}
    if "headline" in lacks:
        failures += headline.check_headline(rendering.get("headline"), bill.source_text)
        added["headline"] = str(rendering.get("headline"))
    if "question" in lacks:
        failures += question.check_question(rendering, bill.source_text)
        added.update({field: rendering[field] for field in question.FIELDS})
    if failures:
        return None, _held(bill, "; ".join(failures), answer.text or "", today), None
    return {**cached, **{field: value.strip() for field, value in added.items()}}, None, None


# Craig's reason rides into a guided bill's prompt as this suffix, appended at
# batch-build time only: prompt.py's template stays byte-identical, and the
# suffix is never part of a later night's unguided prompt.
GUIDANCE_SUFFIX = "\n\nCorrection guidance from the reviewer: {reason}\n"


def _held(bill: Bill, reason: str, raw_text: str, today: date) -> Held:
    row = {
        "item_id": f"plain_english:{bill.bill_key}:{source_hash(bill.source_text)[:8]}",
        "item_kind": "plain_english",
        "source_name": f"{batch.MODEL} (pipeline)",
        # The label rides along so the review queue's absorb can rebuild a
        # complete cache entry from an approved held row on its own.
        "source_label": bill.source_label,
        "said_on": None,
        "exact_text": raw_text,
        "source_url": None,
        # An amendment's row names its parent bill, the queue's unit; the
        # amendment key rides along so the queue's file pass can leave the
        # row unfilled (the queue is bill-keyed) while the row still freezes
        # the amendment itself in plan.
        "bill_key": bill.parent_bill_key or bill.bill_key,
        "bill_title": bill.title,
        "bill_summary": gates.sentences(bill.source_text)[0] if bill.source_text.strip() else "",
        "proposed_side": None,
        "match_type": None,
        "statement_kind": None,
        "reasoning": f"Held unpublished at generation: {reason}",
        "redact": "",
        "proposed_on": today.isoformat(),
    }
    if bill.amendment_key:
        row["amendment_key"] = bill.amendment_key
    return Held(row)


def _correction(bill: Bill, guided: dict, reasoning: str, text: str, today: date) -> Held:
    """A guided bill's answer, held as a correction: it waits for Craig's
    approval in the queue and never reaches the cache on its own."""
    row = _held(bill, reasoning, text, today).row
    row["item_id"] = (
        f"plain_english_fix:{bill.bill_key}:{source_hash(bill.source_text)[:8]}:{guided['attempt']}"
    )
    row["reasoning"] = reasoning
    return Held(row)


def _append_held(held: list, row: dict) -> None:
    """Append a held row, replacing a row of the same item: a bill held again
    for the same source is one item in the queue, not a growing pile."""
    for index, existing in enumerate(held):
        if existing["item_id"] == row["item_id"]:
            held[index] = row
            return
    held.append(row)


def _read_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n")


def month_spent(ledger: dict, today: date) -> int:
    return int(ledger.get("months", {}).get(today.strftime("%Y-%m"), 0))


def main(argv: list[str] | None = None, opener=None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(prog="explainers.generate")
    parser.add_argument("bills", type=Path, help="JSON list of bills to explain")
    parser.add_argument("--out", type=Path, required=True, help="folder for the run's files")
    parser.add_argument("--submit", action="store_true", help="send the batch (needs the API key)")
    parser.add_argument("--collect", action="store_true", help="collect a submitted batch")
    args = parser.parse_args(argv)
    opener = opener or urllib.request.build_opener()
    args.out.mkdir(parents=True, exist_ok=True)
    cache_path, ledger_path = args.out / CACHE, args.out / LEDGER
    cache = _read_json(cache_path, {})
    ledger = _read_json(ledger_path, {"months": {}})
    queue = _read_json(args.out / QUEUE, empty_queue())
    held_rows = _read_json(args.out / HELD, [])
    bills = read_bills(args.bills)
    today = date.today()

    if args.collect:
        return _collect(args, bills, cache, ledger, cache_path, ledger_path, opener, today)

    todo, notes = plan(bills, cache, queue, held_rows)
    for note in notes:
        logging.info(note)
    # A guided bill's prompt is the template plus Craig's reason as a suffix;
    # the batch state records which bills were guided, and at what attempt, so
    # collect can route their answers to the queue as corrections.
    guidance = {
        row["bill_key"]: row
        for row in queue.get("guidance", [])
        if any(
            bill.bill_key == row["bill_key"] and source_hash(bill.source_text) == row["source_hash"]
            for bill in todo
        )
    }
    attempts = queue.get("attempts", {})
    guided = {
        bill_key: {
            "attempt": int(attempts.get(f"{bill_key}:{row['source_hash']}", 0)) + 1,
            "reason": row["reason"],
        }
        for bill_key, row in guidance.items()
    }
    prompts = {
        bill.bill_key: build_prompt(bill)
        + (headline.HEADLINE_SUFFIX if headline.eligible(bill.title, bill.short_title) else "")
        + ("" if bill.amendment_key else question.QUESTION_SUFFIX)
        + (GUIDANCE_SUFFIX.format(reason=guided[bill.bill_key]["reason"]) if bill.bill_key in guided else "")
        for bill in todo
    }
    spent = month_spent(ledger, today)
    optional = {
        bill.bill_key
        for bill in todo
        if bill.bill_key not in guided
        and cache.get(bill.bill_key, {}).get("source_hash") == source_hash(bill.source_text)
    }
    planned = len(prompts)
    prompts = within_cap(prompts, optional, CAP_MICRODOLLARS - spent)
    if len(prompts) < planned:
        notes.append(f"{planned - len(prompts)} cached bills wait for a later batch: the month's cap")
        logging.info(notes[-1])
    todo = [bill for bill in todo if bill.bill_key in prompts]
    (args.out / "batch.jsonl").write_bytes(batch.batch_jsonl(prompts))
    estimate = estimate_microdollars(prompts)
    manifest = {
        "model": batch.MODEL,
        "to_generate": [bill.bill_key for bill in todo],
        "notes": notes,
        "estimated_cost_microdollars": estimate,
        "month_spent_microdollars": spent,
        "cap_microdollars": CAP_MICRODOLLARS,
    }
    _write_json(args.out / "manifest.json", manifest)
    logging.info("%d bills to generate, estimated $%.2f", len(todo), estimate / 1_000_000)
    if not args.submit:
        logging.info("dry run: nothing sent. --submit sends the batch.")
        return 0
    if not todo:
        logging.info("nothing to generate; nothing submitted.")
        return 0
    state_path = args.out / BATCH_STATE
    if state_path.exists():
        # One batch at a time: a state file names a batch this folder sent and
        # no collect has settled, so submitting would overwrite its only
        # record and orphan a paid batch.
        pending = _read_json(state_path, {})
        raise SystemExit(
            f"batch {pending.get('batch_id')} was submitted from here and is not collected yet; "
            "run with --collect first. Nothing submitted."
        )
    if spent + estimate > CAP_MICRODOLLARS:
        raise SystemExit(
            f"the month's cap is ${CAP_MICRODOLLARS / 1_000_000:.0f}: "
            f"${spent / 1_000_000:.2f} spent, "
            f"this batch estimated at ${estimate / 1_000_000:.2f}. Nothing submitted."
        )
    api_key = os.environ.get(batch.API_KEY_VARIABLE)
    if not api_key:
        raise SystemExit(f"{batch.API_KEY_VARIABLE} is not set; nothing submitted.")
    file_id = batch.upload(opener, api_key, (args.out / "batch.jsonl").read_bytes())
    record = batch.create_batch(opener, api_key, file_id)
    # The source hashes ride along: at collect they are the proof of which
    # text each rendering was made from, checked against that night's text.
    state = {
        "batch_id": record["id"],
        "month": today.strftime("%Y-%m"),
        "bills": list(prompts),
        "source_hashes": {bill.bill_key: source_hash(bill.source_text) for bill in todo},
        "guided": guided,
    }
    _write_json(state_path, state)
    logging.info("batch %s submitted for %d bills", record["id"], len(prompts))
    return 0


# Batch statuses that end a batch without answers: it will never complete, so
# it is not "still pending" — its state is retired and its bills planned again.
ENDED_WITHOUT_ANSWERS = ("failed", "expired", "cancelled")


def _collect(args, bills, cache, ledger, cache_path, ledger_path, opener, today) -> int:
    state_path = args.out / BATCH_STATE
    state = _read_json(state_path, None)
    if state is None:
        raise SystemExit(f"no {BATCH_STATE} in the out folder; nothing was submitted from here.")
    api_key = os.environ.get(batch.API_KEY_VARIABLE)
    if not api_key:
        raise SystemExit(f"{batch.API_KEY_VARIABLE} is not set; cannot collect.")
    record = batch.get_batch(opener, api_key, state["batch_id"])
    if record["status"] != "completed":
        if record["status"] in ENDED_WITHOUT_ANSWERS:
            state_path.unlink()
            logging.info(
                "batch %s %s without answers; its state is retired and its bills "
                "will be planned again.",
                state["batch_id"],
                record["status"],
            )
        else:
            logging.info(
                "batch %s is %s; nothing to collect yet.", state["batch_id"], record["status"]
            )
        return 0
    answers = batch.parse_results(batch.download(opener, api_key, record["output_file_id"]))
    if record.get("error_file_id"):
        error_file = batch.download(opener, api_key, record["error_file_id"])
        answers.update(batch.parse_results(error_file))
    by_key = {bill.bill_key: bill for bill in bills}
    submitted_hashes = state.get("source_hashes", {})
    held_path = args.out / HELD
    held = _read_json(held_path, [])
    spent = 0
    for bill_key in state["bills"]:
        answer = answers.get(bill_key) or batch.Answer(None, "no answer in the batch output", 0, 0)
        spent += cost_microdollars(answer.input_tokens, answer.output_tokens)
        bill = by_key.get(bill_key)
        if bill is None:
            logging.info("%s: not among tonight's bills; its answer is set aside.", bill_key)
            continue
        submitted_hash = submitted_hashes.get(bill_key)
        if submitted_hash is not None and submitted_hash != source_hash(bill.source_text):
            # The source changed while the batch ran, so the rendering was
            # made from the earlier text: hold it, never publish or cache it
            # under tonight's hash. Tonight's plan sends the bill again.
            changed_source = _held(
                bill,
                f"the {bill.source_label} changed after the batch was submitted; "
                "the rendering was made from the earlier text",
                answer.text or "",
                today,
            )
            _append_held(held, changed_source.row)
            logging.info("%s: held for review (%s)", bill_key, changed_source.row["reasoning"])
            continue
        guide = (state.get("guided") or {}).get(bill_key)
        cached = cache.get(bill_key, {})
        if guide is None and cached.get("source_hash") == source_hash(bill.source_text):
            published, held_item, note = backfill(bill, answer, cached["rendering"], today)
        else:
            published, held_item, note = route(bill, answer, today)
        if guide is not None and published is not None:
            # A guided answer never publishes unreviewed, however good it is:
            # it waits in the queue as a correction for Craig's approval.
            correction = _correction(
                bill,
                guide,
                "Correction, awaiting approval: regenerated with the reviewer's "
                f"guidance — {guide['reason']}",
                json.dumps(published),
                today,
            )
            _append_held(held, correction.row)
            logging.info("%s: correction held for review", bill_key)
        elif guide is not None and held_item is not None:
            correction = _correction(
                bill,
                guide,
                f"Correction, awaiting approval: {held_item.row['reasoning']}",
                held_item.row["exact_text"],
                today,
            )
            _append_held(held, correction.row)
            logging.info("%s: correction held for review (%s)", bill_key, held_item.row["reasoning"])
        elif published is not None:
            cache[bill_key] = {"source_hash": published["source_hash"], "rendering": published}
            logging.info("%s: published", bill_key)
        elif held_item is not None:
            _append_held(held, held_item.row)
            logging.info("%s: held for review (%s)", bill_key, held_item.row["reasoning"])
        else:
            logging.info(note)
    months = ledger.setdefault("months", {})
    month = state["month"]
    months[month] = int(months.get(month, 0)) + spent
    _write_json(cache_path, cache)
    _write_json(ledger_path, ledger)
    _write_json(held_path, held)
    explainers = {
        bill.bill_key: cache[bill.bill_key]["rendering"] for bill in bills if bill.bill_key in cache
    }
    _write_json(args.out / "explainers.json", explainers)
    # Settled: retire the batch state, so no later collect can charge the
    # ledger or append the held rows a second time.
    state_path.unlink()
    logging.info(
        "batch collected: $%.2f this batch, $%.2f in %s", spent / 1e6, months[month] / 1e6, month
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
