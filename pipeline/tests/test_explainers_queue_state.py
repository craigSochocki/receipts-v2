"""The review queue's word in generation: freeze, retire, guidance, corrections.

queue.json is the queue's instructions to the pipeline, written by the
nightly's absorb steps; held.json's rows are the freeze. These tests drive
generate.py the way the nightly does, with a fake Batch API.
"""

import io
import json
from pathlib import Path

from explainers import batch, generate
from explainers.prompt import Bill

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
S2_SOURCE = (FIXTURES / "s2_source.txt").read_text()
S2_RENDERING = (FIXTURES / "s2_rendering.json").read_text()
S2_HASH = generate.source_hash(S2_SOURCE)
REASON = "Keep it to the tax-credit point only."


def s2() -> Bill:
    return Bill(
        bill_key="119-s-2",
        title="Secure America Act",
        short_title="Secure America Act",
        source_text=S2_SOURCE,
    )


def queue_state(**overrides) -> dict:
    state = {"guidance": [], "dropped": [], "attempts": {}, "applied_item_ids": []}
    return {**state, **overrides}


def held_row(item_id: str) -> dict:
    return {"item_id": item_id, "bill_key": "119-s-2"}


def test_the_queue_door_held_dropped_guided_and_changed() -> None:
    bill = s2()
    cache = {"119-s-2": {"source_hash": S2_HASH}}
    # A held row freezes the pair: not planned, and said so.
    todo, notes = generate.plan([bill], {}, held=[held_row(f"plain_english:119-s-2:{S2_HASH[:8]}")])
    assert todo == [] and any("waiting in the review queue" in note for note in notes)
    # A correction row freezes it too.
    todo, _ = generate.plan(
        [bill], {}, held=[held_row(f"plain_english_fix:119-s-2:{S2_HASH[:8]}:1")]
    )
    assert todo == []
    # A retired pair is skipped — until the source changes.
    dropped = queue_state(dropped=[{"bill_key": "119-s-2", "source_hash": S2_HASH}])
    todo, notes = generate.plan([bill], {}, queue=dropped)
    assert todo == [] and any("retired in the review queue" in note for note in notes)
    changed = Bill(
        bill_key="119-s-2", title="Secure America Act", short_title=None,
        source_text=S2_SOURCE + " More text.",
    )
    todo, _ = generate.plan([changed], {}, queue=dropped)
    assert todo == [changed]
    # Guidance overrides both the cache and the freeze: Craig sent it back.
    guided = queue_state(guidance=[{"item_id": "x", "bill_key": "119-s-2", "source_hash": S2_HASH,
                                     "reason": REASON, "attempt": 1}])
    todo, notes = generate.plan([bill], cache, queue=guided,
                                held=[held_row(f"plain_english:119-s-2:{S2_HASH[:8]}")])
    assert todo == [bill] and any("sent back by the reviewer" in note for note in notes)


class FakeBatch:
    """The Batch API for one completed batch whose only answer is S. 2's."""

    def __init__(self, answer_text: str) -> None:
        self.answer_text = answer_text

    def open(self, request, timeout=None):
        url = request.full_url
        if url.endswith("/files"):
            body: dict = {"id": "file-1"}
        elif url.endswith("/batches"):
            body = {"id": "batch-1", "status": "validating"}
        elif "/batches/" in url:
            body = {"id": "batch-1", "status": "completed", "output_file_id": "file-out"}
        elif url.endswith("/files/file-out/content"):
            row = {
                "custom_id": "119-s-2",
                "response": {
                    "status_code": 200,
                    "body": {
                        "output_text": self.answer_text,
                        "usage": {"input_tokens": 900, "output_tokens": 200},
                    },
                },
                "error": None,
            }
            return io.BytesIO((json.dumps(row) + "\n").encode())
        else:  # pragma: no cover
            raise AssertionError(url)
        return io.BytesIO(json.dumps(body).encode())


def bills_file(tmp_path: Path) -> Path:
    path = tmp_path / "bills.json"
    path.write_text(json.dumps([{
        "bill_key": "119-s-2",
        "title": "Secure America Act",
        "short_title": "Secure America Act",
        "summary_text": S2_SOURCE,
    }]))
    return path


def guided_out(tmp_path: Path, attempts: dict | None = None) -> Path:
    out = tmp_path / "out"
    out.mkdir()
    state = queue_state(
        guidance=[{"item_id": f"plain_english:119-s-2:{S2_HASH[:8]}", "bill_key": "119-s-2",
                   "source_hash": S2_HASH, "reason": REASON, "attempt": 1}],
        attempts=attempts or {},
    )
    (out / "queue.json").write_text(json.dumps(state))
    return out


def test_guidance_reaches_the_batch_file_verbatim_and_only_for_the_guided_bill(
    tmp_path: Path,
) -> None:
    out = guided_out(tmp_path)
    other = tmp_path / "bills2.json"
    other.write_text(json.dumps([
        {"bill_key": "119-s-2", "title": "Secure America Act", "short_title": "Secure America Act",
         "summary_text": S2_SOURCE},
        {"bill_key": "119-s-3", "title": "Another Act", "short_title": None,
         "summary_text": "A short summary of another bill entirely."},
    ]))
    assert generate.main([str(other), "--out", str(out)], opener=FakeBatch("")) == 0
    lines = {}
    for line in (out / "batch.jsonl").read_text().splitlines():
        row = json.loads(line)
        lines[row["custom_id"]] = row["body"]["input"]
    assert lines["119-s-2"].endswith(f"\n\nCorrection guidance from the reviewer: {REASON}\n")
    assert "Correction guidance" not in lines["119-s-3"]


def submit_and_collect(tmp_path: Path, out: Path, answer_text: str, monkeypatch) -> None:
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    fake = FakeBatch(answer_text)
    path = bills_file(tmp_path)
    assert generate.main([str(path), "--out", str(out), "--submit"], opener=fake) == 0
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0


def test_a_guided_pass_collects_as_a_correction_row_never_a_cache_entry(
    tmp_path: Path, monkeypatch
) -> None:
    out = guided_out(tmp_path)
    submit_and_collect(tmp_path, out, S2_RENDERING, monkeypatch)
    assert json.loads((out / "cache.json").read_text()) == {}
    assert json.loads((out / "explainers.json").read_text()) == {}
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    row = held[0]
    assert row["item_id"] == f"plain_english_fix:119-s-2:{S2_HASH[:8]}:1"
    assert "Correction, awaiting approval" in row["reasoning"]
    assert REASON in row["reasoning"]
    assert json.loads(row["exact_text"])["plain_english"].startswith("The bill provides $70 billion")
    assert row["source_label"] == "CRS summary"


def test_a_guided_failure_collects_as_a_correction_row_with_the_gate_reasons(
    tmp_path: Path, monkeypatch
) -> None:
    out = guided_out(tmp_path, attempts={"119-s-2:" + S2_HASH: 1})
    bad = json.loads(S2_RENDERING)
    bad["plain_english"] = "This act rescinds unobligated funds."
    submit_and_collect(tmp_path, out, json.dumps(bad), monkeypatch)
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    row = held[0]
    # The attempt count rides in from the queue state: this is regeneration 2.
    assert row["item_id"] == f"plain_english_fix:119-s-2:{S2_HASH[:8]}:2"
    assert "rescinds" in row["reasoning"]
    assert "rescinds" in row["exact_text"]
    assert json.loads((out / "cache.json").read_text()) == {}


def test_a_held_row_replaces_its_twin_instead_of_appending(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    out.mkdir()
    stale = {
        "item_id": f"plain_english:119-s-2:{S2_HASH[:8]}",
        "bill_key": "119-s-2",
        "reasoning": "Held unpublished at generation: an older failure",
    }
    (out / "held.json").write_text(json.dumps([stale]))
    bad = json.loads(S2_RENDERING)
    bad["plain_english"] = "This act rescinds unobligated funds."
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    fake = FakeBatch(json.dumps(bad))
    path = bills_file(tmp_path)
    # Plan would freeze the bill while its row sits in held.json, so the batch
    # is submitted from a folder whose held rows were filed into the queue —
    # the absorb posture — then the collect lands in this one.
    submit_out = tmp_path / "submit"
    assert generate.main([str(path), "--out", str(submit_out), "--submit"], opener=fake) == 0
    (out / "batch-state.json").write_bytes((submit_out / "batch-state.json").read_bytes())
    assert generate.main([str(path), "--out", str(out), "--collect"], opener=fake) == 0
    held = json.loads((out / "held.json").read_text())
    assert len(held) == 1
    assert "rescinds" in held[0]["reasoning"]
    assert held[0]["source_label"] == "CRS summary"
