"""Absorb: the review queue's D1 items drain into the nightly's run folder, and back out.

apply_decisions and file_items are driven here against a local SQLite stand-in for D1 (the
publish.d1 mold), with the queue tables as site/functions/api/review/queue.ts creates them.
"""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from explainers import queue
from explainers.generate import source_hash
from publish.d1 import SqliteD1

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
SOURCE = (FIXTURES / "s2_source.txt").read_text()
RENDERING = json.loads((FIXTURES / "s2_rendering.json").read_text())
HASH = source_hash(SOURCE)
HASH8 = HASH[:8]
BILL = "119-s-2"
HELD_ID = f"plain_english:{BILL}:{HASH8}"
FIX_ID = f"plain_english_fix:{BILL}:{HASH8}:1"
FLAG_ID = f"plain_english_flag:{BILL}:{HASH8}"
NOW = datetime(2026, 12, 21, 7, 0, tzinfo=UTC)
SNAPSHOT = "2026-12-21.1"
REASON = "Keep it to the tax-credit point only."

SCHEMA = (
    (
        "CREATE TABLE explainer_queue_items (item_id TEXT PRIMARY KEY, kind TEXT NOT NULL,"
        " bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, bill_title TEXT, bill_summary TEXT,"
        " reasoning TEXT, rendering TEXT, flag_count INTEGER NOT NULL DEFAULT 0,"
        " attempt INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'waiting'"
        " CHECK (status IN ('waiting', 'decided')), decision TEXT"
        " CHECK (decision IN ('approved', 'rejected')), decision_reason TEXT,"
        " first_filed_at TEXT NOT NULL, decided_at TEXT, absorbed_night TEXT)"
    ),
    (
        "CREATE TABLE explainer_flags (id INTEGER PRIMARY KEY AUTOINCREMENT, bill_key TEXT NOT NULL,"
        " source_hash TEXT NOT NULL, ip_hash TEXT NOT NULL, filed_at TEXT NOT NULL, absorbed_night TEXT)"
    ),
    (
        "CREATE TABLE explainer_queue_events (id INTEGER PRIMARY KEY AUTOINCREMENT, item_id TEXT NOT NULL,"
        " item_kind TEXT NOT NULL, bill_key TEXT NOT NULL, source_hash TEXT NOT NULL, event TEXT NOT NULL,"
        " reason TEXT, at TEXT NOT NULL, copied_at TEXT)"
    ),
)


def d1_with(tmp_path: Path) -> SqliteD1:
    d1 = SqliteD1(str(tmp_path / "d1.sqlite"))
    for statement in SCHEMA:
        d1.execute(statement)
    return d1


def add_item(d1: SqliteD1, item_id: str = HELD_ID, kind: str = "held", **overrides) -> dict:
    item = {
        "item_id": item_id, "kind": kind, "bill_key": BILL, "source_hash": HASH,
        "bill_title": "Secure America Act", "bill_summary": "This act provides funding.",
        "reasoning": "Held unpublished at generation: a gate failed", "rendering": json.dumps(RENDERING),
        "flag_count": 0, "attempt": 0, "status": "waiting", "decision": None,
        "decision_reason": None, "first_filed_at": "2026-12-21T05:00:00.000Z",
        "decided_at": None, "absorbed_night": None,
    }
    item.update(overrides)
    columns = ", ".join(item)
    d1.execute(
        f"insert into explainer_queue_items ({columns}) values ({', '.join('?' * len(item))})",
        list(item.values()),
    )
    return item


def decide(d1: SqliteD1, item_id: str, decision: str, reason: str = "") -> None:
    d1.execute(
        "update explainer_queue_items set status = 'decided', decision = ?, decision_reason = ?,"
        " decided_at = '2026-12-21T06:00:00.000Z' where item_id = ?",
        [decision, reason, item_id],
    )


def add_flag(d1: SqliteD1, ip_hash: str = "ip-1", filed_at: str = "2026-12-21T06:00:00.000Z",
             bill_key: str = BILL, digest: str = HASH) -> None:
    d1.execute(
        "insert into explainer_flags (bill_key, source_hash, ip_hash, filed_at) values (?, ?, ?, ?)",
        [bill_key, digest, ip_hash, filed_at],
    )


def run_dir(tmp_path: Path, cache=None, held=None, queue_state=None) -> Path:
    run = tmp_path / "run"
    run.mkdir(parents=True, exist_ok=True)
    (run / "cache.json").write_text(json.dumps(cache or {}))
    (run / "held.json").write_text(json.dumps(held or []))
    state = {"guidance": [], "dropped": [], "attempts": {}, "applied_item_ids": []}
    (run / "queue.json").write_text(json.dumps({**state, **(queue_state or {})}))
    return run


def held_row(item_id: str = HELD_ID, text: str | None = None) -> dict:
    return {
        "item_id": item_id, "bill_key": BILL, "bill_title": "Secure America Act",
        "bill_summary": "This act provides funding.", "source_label": "CRS summary",
        "reasoning": "Held unpublished at generation: a gate failed",
        "exact_text": json.dumps(RENDERING) if text is None else text,
    }


def bills_file(tmp_path: Path, source: str = SOURCE) -> Path:
    path = tmp_path / "bills.json"
    path.write_text(json.dumps([{"bill_key": BILL, "summary_text": source}]))
    return path


def read(run: Path, name: str):
    return json.loads((run / name).read_text())


def items(d1: SqliteD1) -> list[dict]:
    return d1.query("select * from explainer_queue_items order by item_id")


def events(d1: SqliteD1) -> list[tuple]:
    rows = d1.query("select item_id, event, reason from explainer_queue_events order by id")
    return [(row["item_id"], row["event"], row["reason"]) for row in rows]


def published_rendering() -> dict:
    # The cache entry route() builds: the rendering's three fields, its source and its hash.
    # (The raw answer the fixture carries also has main_pieces; route() doesn't cache it.)
    fields = {name: RENDERING[name] for name in ("plain_english", "if_it_passes", "short_line")}
    return {**fields, "source": "CRS summary", "source_hash": HASH}


# -- apply: decision semantics -------------------------------------------------


def test_an_approved_held_item_publishes_into_the_cache(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1

    assert read(run, "cache.json") == {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    assert read(run, "held.json") == []  # the decided row leaves, or it would refile forever
    assert read(run, "queue.json")["applied_item_ids"] == [HELD_ID]
    [item] = items(d1)
    assert item["absorbed_night"] == SNAPSHOT  # stamped, deleted only by a later night's prune
    assert events(d1) == [(HELD_ID, "approved", None), (HELD_ID, "published", None)]


def test_an_approved_correction_publishes_the_rendering_it_carries(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, FIX_ID, "correction", attempt=1, rendering=json.dumps(published_rendering()))
    decide(d1, FIX_ID, "approved")
    run = run_dir(tmp_path, held=[held_row(FIX_ID, json.dumps(published_rendering()))])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    assert read(run, "cache.json")[BILL]["rendering"] == published_rendering()
    assert read(run, "held.json") == []


def test_an_unparseable_approval_is_a_logged_no_op(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, rendering="the model rambled, not JSON")
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    assert read(run, "cache.json") == {}
    assert read(run, "held.json") == []
    [(item_id, event, reason)] = events(d1)
    assert (item_id, event) == (HELD_ID, "approved") and "nothing published" in (reason or "")


HR1_RENDERING = json.loads((FIXTURES / "hr1_rendering.json").read_text())


def test_an_approved_massive_held_item_publishes_with_its_pieces(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, rendering=json.dumps(HR1_RENDERING))
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row(text=json.dumps(HR1_RENDERING))])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    rendering = read(run, "cache.json")[BILL]["rendering"]
    assert rendering["main_pieces"] == HR1_RENDERING["main_pieces"]
    assert rendering["source"] == "CRS summary" and rendering["source_hash"] == HASH


def test_an_approved_item_with_broken_pieces_is_a_logged_no_op(tmp_path: Path) -> None:
    broken = {**RENDERING, "main_pieces": "the pieces, as one string"}
    d1 = d1_with(tmp_path)
    add_item(d1, rendering=json.dumps(broken))
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row(text=json.dumps(broken))])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    assert read(run, "cache.json") == {}
    [(item_id, event, reason)] = events(d1)
    assert (item_id, event) == (HELD_ID, "approved") and "nothing published" in (reason or "")


def test_a_reject_with_a_reason_becomes_guidance(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "rejected", REASON)
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    state = read(run, "queue.json")
    assert state["guidance"] == [
        {"item_id": HELD_ID, "bill_key": BILL, "source_hash": HASH, "reason": REASON, "attempt": 1}
    ]
    assert state["dropped"] == []
    assert read(run, "held.json") == []
    assert events(d1) == [(HELD_ID, "rejected", REASON), (HELD_ID, "regenerating", REASON)]


def test_a_bare_reject_of_a_held_item_retires_the_pair(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "rejected")
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    state = read(run, "queue.json")
    assert state["dropped"] == [{"bill_key": BILL, "source_hash": HASH}]
    assert state["guidance"] == []
    assert events(d1) == [(HELD_ID, "rejected", None), (HELD_ID, "retired", None)]


def test_a_bare_reject_of_a_flag_dismisses_it_and_changes_nothing(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, FLAG_ID, "flag", reasoning="Flagged by readers", rendering=None, flag_count=3)
    decide(d1, FLAG_ID, "rejected")
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache)

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    state = read(run, "queue.json")
    assert state["dropped"] == [] and state["guidance"] == []
    assert read(run, "cache.json") == cache  # the published rendering stands
    assert events(d1) == [(FLAG_ID, "rejected", None), (FLAG_ID, "dismissed", None)]


def test_a_flag_approval_sends_it_back_with_the_flag_as_guidance(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, FLAG_ID, "flag", reasoning="Flagged by readers", rendering=None, flag_count=3)
    decide(d1, FLAG_ID, "approved")
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache)

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    [guidance] = read(run, "queue.json")["guidance"]
    assert guidance["reason"] == queue.FLAG_GUIDANCE
    assert read(run, "cache.json") == cache  # a flag never unpublishes
    assert events(d1) == [(FLAG_ID, "approved", None), (FLAG_ID, "regenerating", queue.FLAG_GUIDANCE)]


def test_a_bare_reject_of_a_flag_origin_correction_dismisses_it(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, FIX_ID, "correction", attempt=1, rendering=json.dumps(published_rendering()))
    decide(d1, FIX_ID, "rejected")
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache, held=[held_row(FIX_ID, json.dumps(published_rendering()))])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    state = read(run, "queue.json")
    assert state["dropped"] == []  # the published rendering stands; nothing retires
    assert read(run, "held.json") == []
    assert events(d1) == [(FIX_ID, "rejected", None), (FIX_ID, "dismissed", None)]


def test_a_bare_reject_of_a_held_origin_correction_retires_the_pair(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1, FIX_ID, "correction", attempt=1, rendering=json.dumps(published_rendering()))
    decide(d1, FIX_ID, "rejected")
    run = run_dir(tmp_path, held=[held_row(FIX_ID, json.dumps(published_rendering()))])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    assert read(run, "queue.json")["dropped"] == [{"bill_key": BILL, "source_hash": HASH}]
    assert events(d1) == [(FIX_ID, "rejected", None), (FIX_ID, "retired", None)]


# -- apply: prune the proven, idempotency --------------------------------------


def test_apply_prunes_what_the_restored_record_proves(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)  # applied last night; its id is in the restored record
    decide(d1, HELD_ID, "approved")
    add_flag(d1)
    d1.execute("update explainer_flags set absorbed_night = '2026-12-20.3'")
    d1.execute(
        "insert into explainer_queue_events (item_id, item_kind, bill_key, source_hash, event, at, copied_at)"
        " values (?, 'held', ?, ?, 'filed', '2026-12-01T00:00:00+00:00', '2026-12-01T00:00:00+00:00')",
        [HELD_ID, BILL, HASH],
    )
    run = run_dir(tmp_path, queue_state={"applied_item_ids": [HELD_ID]})

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 0
    assert items(d1) == []
    assert d1.query("select * from explainer_flags") == []
    assert d1.query("select * from explainer_queue_events") == []


def test_a_second_apply_of_the_same_decisions_changes_nothing(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "rejected", REASON)
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    after_first = {name: (run / name).read_bytes() for name in ("cache.json", "held.json", "queue.json")}
    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 0
    assert {name: (run / name).read_bytes() for name in after_first} == after_first
    assert len(events(d1)) == 2


def test_a_lost_store_reapplies_without_duplicating(tmp_path: Path) -> None:
    # Night one applies the approval, then its Store fails: the state record that lands is
    # the older one, without the application. Night two restores that older record — the
    # decision is still in D1, still decided — and re-applies it, once.
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row()])
    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=False) == 1
    assert len(events(d1)) == 2

    restored = run_dir(tmp_path / "restored", held=[held_row()])  # the older record: no cache, no applied ids
    assert queue.apply_decisions(d1, restored, "2026-12-22.1", NOW + timedelta(days=1), dry_run=False) == 1
    assert read(restored, "cache.json")[BILL]["rendering"] == published_rendering()
    assert read(restored, "queue.json")["applied_item_ids"] == [HELD_ID]
    assert len(events(d1)) == 2  # the re-application wrote no second set of events


def test_apply_dry_run_writes_nothing_anywhere(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)
    decide(d1, HELD_ID, "approved")
    run = run_dir(tmp_path, held=[held_row()])
    before = {path.name: path.read_bytes() for path in run.iterdir()}

    assert queue.apply_decisions(d1, run, SNAPSHOT, NOW, dry_run=True) == 1
    assert {path.name: path.read_bytes() for path in run.iterdir()} == before
    [item] = items(d1)
    assert item["absorbed_night"] is None
    assert events(d1) == []


# -- file: held rows, guidance, flags, pruning ---------------------------------


def test_file_turns_a_held_row_into_a_waiting_item(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    run = run_dir(tmp_path, held=[held_row()])

    assert queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False) == 1
    [item] = items(d1)
    assert item["item_id"] == HELD_ID and item["kind"] == "held" and item["status"] == "waiting"
    assert item["source_hash"] == HASH and item["rendering"] == json.dumps(RENDERING)
    assert item["first_filed_at"] == "2026-12-21T07:00:00.000Z"
    assert events(d1) == [(HELD_ID, "filed", None)]
    assert read(run, "held.json") == [held_row()]  # the row stays: it is the plan's freeze

    # Filing again changes nothing: the item already lives in D1.
    assert queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False) == 0
    assert len(items(d1)) == 1 and len(events(d1)) == 1


HJRES72_SOURCE = (FIXTURES / "hjres72_source.txt").read_text()
HJRES72_HASH = source_hash(HJRES72_SOURCE)
HJRES72 = "119-hjres-72"
HJRES72_HELD_ID = f"plain_english:{HJRES72}:{HJRES72_HASH[:8]}"


def fallback_bills_file(tmp_path: Path) -> Path:
    path = tmp_path / "bills-fallback.json"
    record = {
        "bill_key": HJRES72, "summary_text": "", "treatment": "fallback",
        "source_text": HJRES72_SOURCE, "source_label": "bill text",
    }
    path.write_text(json.dumps([record]))
    return path


def fallback_held_row() -> dict:
    return {
        "item_id": HJRES72_HELD_ID, "bill_key": HJRES72,
        "bill_title": "Terminating the national emergency",
        "bill_summary": "Resolved by the Senate and House of Representatives",
        "source_label": "bill text",
        "reasoning": "Held unpublished at generation: a gate failed",
        "exact_text": "{}",
    }


def test_file_files_a_fallback_held_row_by_its_texts_hash(tmp_path: Path) -> None:
    # A fallback bill's summary is empty; the row is filed against the hash of
    # the fallback text it was held from, or the file pass would prune it as
    # stale against the empty summary's hash.
    d1 = d1_with(tmp_path)
    run = run_dir(tmp_path, held=[fallback_held_row()])

    assert queue.file_items(d1, run, fallback_bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False) == 1
    [item] = items(d1)
    assert item["item_id"] == HJRES72_HELD_ID and item["source_hash"] == HJRES72_HASH
    assert read(run, "held.json") == [fallback_held_row()]


AMENDMENT_SOURCE = "To prohibit the use of appropriated amounts by DOGE."
AMENDMENT_HASH = source_hash(AMENDMENT_SOURCE)
AMENDMENT_HELD_ID = f"plain_english:amdt-119-s-2360:{AMENDMENT_HASH[:8]}"


def amendment_held_row() -> dict:
    return {
        "item_id": AMENDMENT_HELD_ID, "bill_key": BILL, "amendment_key": "119-s-2360",
        "bill_title": "Secure America Act",
        "bill_summary": "To prohibit the use of appropriated amounts by DOGE.",
        "source_label": "the amendment's official purpose",
        "reasoning": "Held unpublished at generation: a gate failed",
        "exact_text": "{}",
    }


def bills_file_with_amendment(tmp_path: Path) -> Path:
    path = tmp_path / "bills-with-amendment.json"
    records = [
        {"bill_key": BILL, "summary_text": SOURCE},
        {
            "amendment_key": "119-s-2360", "bill_key": BILL, "summary_text": "",
            "treatment": "amendment", "source_text": AMENDMENT_SOURCE,
            "source_label": "the amendment's official purpose",
        },
    ]
    path.write_text(json.dumps(records))
    return path


def test_file_leaves_an_amendments_held_row_unfiled_and_its_parent_unaffected(
    tmp_path: Path,
) -> None:
    # The queue is bill-keyed: an amendment's held row names its parent bill but
    # carries the amendment's hash, so filing it would file it against the wrong
    # source. It stays in held.json (generate's plan reads it as the freeze),
    # and the parent bill's own held row files against the parent's hash even
    # though the amendment record rides in the same bills.json.
    d1 = d1_with(tmp_path)
    run = run_dir(tmp_path, held=[held_row(), amendment_held_row()])

    filed = queue.file_items(d1, run, bills_file_with_amendment(tmp_path), SNAPSHOT, NOW, dry_run=False)
    assert filed == 1
    assert [item["item_id"] for item in items(d1)] == [HELD_ID]
    assert events(d1) == [(HELD_ID, "filed", None)]
    assert read(run, "held.json") == [held_row(), amendment_held_row()]


def test_file_spends_the_guidance_a_correction_answers(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    correction = held_row(FIX_ID, json.dumps(published_rendering()))
    correction["reasoning"] = "Correction, awaiting approval: regenerated with the reviewer's guidance"
    guidance = [{"item_id": HELD_ID, "bill_key": BILL, "source_hash": HASH, "reason": REASON, "attempt": 1}]
    run = run_dir(tmp_path, held=[correction], queue_state={"guidance": guidance})

    assert queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False) == 1
    [item] = items(d1)
    assert item["kind"] == "correction" and item["attempt"] == 1
    state = read(run, "queue.json")
    assert state["guidance"] == []
    assert state["attempts"] == {f"{BILL}:{HASH}": 1}


def test_file_prunes_a_stale_held_row_and_its_waiting_item(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)  # waiting on the old source
    run = run_dir(tmp_path, held=[held_row()])
    changed = bills_file(tmp_path, SOURCE + " A new sentence changes the text.")

    assert queue.file_items(d1, run, changed, SNAPSHOT, NOW, dry_run=False) == 0
    assert read(run, "held.json") == []
    assert items(d1) == []
    assert [event for _, event, _ in events(d1)] == ["pruned", "pruned"]


def test_flags_aggregate_into_one_item_and_stamp_their_rows(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    for index in range(3):
        add_flag(d1, ip_hash=f"ip-{index}")
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache)

    queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False)
    [item] = items(d1)
    assert item["item_id"] == FLAG_ID and item["kind"] == "flag" and item["flag_count"] == 3
    assert item["rendering"] is None  # the page reads the flagged words from the snapshot
    assert events(d1) == [(FLAG_ID, "flag_filed", "3")]
    rows = d1.query("select absorbed_night from explainer_flags")
    assert {row["absorbed_night"] for row in rows} == {SNAPSHOT}


def test_flags_bump_a_live_item_instead_of_filing_a_second(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_item(d1)  # the held item for the same (bill, source) is already live
    add_flag(d1)
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache)

    queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False)
    [item] = items(d1)
    assert item["item_id"] == HELD_ID and item["flag_count"] == 1
    assert events(d1) == [(HELD_ID, "flag_filed", "1")]


def test_flags_for_an_unpublished_rendering_are_discarded(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_flag(d1)
    run = run_dir(tmp_path)  # empty cache: nothing published at that hash

    queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False)
    assert items(d1) == []
    [(item_id, event, reason)] = events(d1)
    assert (item_id, event) == (FLAG_ID, "pruned") and "no published rendering" in (reason or "")
    [row] = d1.query("select absorbed_night from explainer_flags")
    assert row["absorbed_night"] == SNAPSHOT  # stamped either way: they were aggregated


def test_flags_past_the_per_reader_cap_are_discarded(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    for minute in range(7):  # one reader, seven taps inside the hour: five count
        add_flag(d1, ip_hash="ip-1", filed_at=f"2026-12-21T06:0{minute}:00.000Z")
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache)

    queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=False)
    [item] = items(d1)
    assert item["flag_count"] == 5
    assert events(d1) == [
        (FLAG_ID, "flag_filed", "5"),
        (FLAG_ID, "pruned", "2 reader flags past the 5-per-hour per-reader cap; discarded"),
    ]


def test_file_dry_run_writes_nothing_anywhere(tmp_path: Path) -> None:
    d1 = d1_with(tmp_path)
    add_flag(d1)
    cache = {BILL: {"source_hash": HASH, "rendering": published_rendering()}}
    run = run_dir(tmp_path, cache=cache, held=[held_row()])
    before = {path.name: path.read_bytes() for path in run.iterdir()}

    queue.file_items(d1, run, bills_file(tmp_path), SNAPSHOT, NOW, dry_run=True)
    assert {path.name: path.read_bytes() for path in run.iterdir()} == before
    assert items(d1) == [] and events(d1) == []
    [row] = d1.query("select absorbed_night from explainer_flags")
    assert row["absorbed_night"] is None
