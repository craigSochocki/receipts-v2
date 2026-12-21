"""The explainers' state record in the bucket: stored after the plan, restored before produce."""

import io
import json
from pathlib import Path

import pytest

from explainers import batch, generate
from publish.explainers import restore_explainers, store_explainers
from publish.store import LocalStore, ObjectDiffers

FIXTURES = Path(__file__).parent / "fixtures" / "explainers"
S2_SOURCE = (FIXTURES / "s2_source.txt").read_text()
S2_RENDERING = (FIXTURES / "s2_rendering.json").read_text()


def run_folder(tmp_path: Path, name: str = "run") -> Path:
    folder = tmp_path / name
    folder.mkdir()
    cache = {"119-s-2": {"source_hash": "ab12", "rendering": {"plain_english": "…"}}}
    (folder / "cache.json").write_text(json.dumps(cache, indent=2) + "\n")
    (folder / "ledger.json").write_text(json.dumps({"months": {"2026-12": 42}}, indent=2) + "\n")
    (folder / "held.json").write_text("[]\n")
    return folder


def test_store_then_restore_is_byte_identical(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    run = run_folder(tmp_path)
    assert store_explainers(store, run, "2026-12-20") == "2026-12-20"

    back = tmp_path / "next"
    assert restore_explainers(store, back) == "2026-12-20"
    for name in ("cache.json", "ledger.json", "held.json"):
        assert (back / name).read_bytes() == (run / name).read_bytes()
    # batch-state.json wasn't in the run folder, so it isn't in the record either.
    assert not (back / "batch-state.json").exists()
    record = json.loads(store.get("explainers/nights/2026-12-20.json"))
    assert record["snapshot"] == "2026-12-20" and set(record["files"]) == {
        "cache.json",
        "ledger.json",
        "held.json",
    }


def test_pending_batch_keeps_the_exact_nightly_record(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    run = tmp_path / "run"
    run.mkdir()
    files = {
        "cache.json": {},
        "ledger.json": {"months": {"2026-12": 42}},
        "held.json": [],
        "batch-state.json": {"batch_id": "batch-1"},
        # queue.json joined the record with the review-queue build (Q4): the
        # queue's instructions to the pipeline are state like any other.
        "queue.json": {"guidance": [], "dropped": [], "attempts": {}, "applied_item_ids": []},
    }
    for name, value in files.items():
        (run / name).write_text(json.dumps(value))
    (run / "manifest.json").write_text("{}")
    store_explainers(store, run, "2026-12-20")
    expected = json.dumps({"snapshot": "2026-12-20", "files": files}, indent=2) + "\n"
    assert store.get("explainers/nights/2026-12-20.json") == expected.encode()


def test_restore_reads_the_newest_night_and_every_night_is_kept(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    store_explainers(store, run_folder(tmp_path, "one"), "2026-12-20")
    later = run_folder(tmp_path, "two")
    (later / "ledger.json").write_text(json.dumps({"months": {"2026-12": 100}}, indent=2) + "\n")
    store_explainers(store, later, "2026-12-21")

    back = tmp_path / "next"
    assert restore_explainers(store, back) == "2026-12-21"
    assert json.loads((back / "ledger.json").read_text())["months"] == {"2026-12": 100}
    assert store.get("explainers/nights/2026-12-20.json") is not None


def test_storing_a_night_again_with_other_state_is_refused(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    run = run_folder(tmp_path)
    store_explainers(store, run, "2026-12-20")
    (run / "ledger.json").write_text(json.dumps({"months": {"2026-12": 43}}, indent=2) + "\n")
    with pytest.raises(ObjectDiffers, match="another night's explainer state"):
        store_explainers(store, run, "2026-12-20")
    # Storing the same state again under the same night is fine.
    (run / "ledger.json").write_text(json.dumps({"months": {"2026-12": 42}}, indent=2) + "\n")
    assert store_explainers(store, run, "2026-12-20") == "2026-12-20"


def test_restore_before_the_first_night_starts_empty(tmp_path):
    back = tmp_path / "run"
    assert restore_explainers(LocalStore(tmp_path / "bucket"), back) is None
    assert not back.exists()


def test_a_latest_pointing_at_a_missing_record_is_corruption_not_a_first_night(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    latest = json.dumps({"night": "2026-12-20"}).encode()
    store.put("explainers/latest.json", latest, "application/json")
    with pytest.raises(SystemExit, match="doesn't have"):
        restore_explainers(store, tmp_path / "run")


class FakeBatch:
    """The Batch API for one completed batch whose only answer is S. 2's."""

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
                        "output_text": S2_RENDERING,
                        "usage": {"input_tokens": 900, "output_tokens": 200},
                    },
                },
                "error": None,
            }
            return io.BytesIO((json.dumps(row) + "\n").encode())
        else:  # pragma: no cover
            raise AssertionError(url)
        return io.BytesIO(json.dumps(body).encode())


def test_a_batch_submitted_one_night_is_collected_the_next(tmp_path, monkeypatch):
    """The round trip this slice exists for: submit, store the state, restore it into a
    fresh folder (the next night), collect — the spend lands in the restored ledger and
    the rendering in the restored cache, and the night after that plans nothing new."""
    monkeypatch.setenv(batch.API_KEY_VARIABLE, "test-key")
    store = LocalStore(tmp_path / "bucket")
    bills = tmp_path / "bills.json"
    bills.write_text(
        json.dumps(
            [
                {
                    "bill_key": "119-s-2",
                    "title": "Secure America Act",
                    "short_title": "Secure America Act",
                    "summary_text": S2_SOURCE,
                }
            ]
        )
    )
    monday = tmp_path / "monday"
    assert generate.main([str(bills), "--out", str(monday), "--submit"], opener=FakeBatch()) == 0
    store_explainers(store, monday, "2026-12-20")

    tuesday = tmp_path / "tuesday"
    assert restore_explainers(store, tuesday) == "2026-12-20"
    assert generate.main([str(bills), "--out", str(tuesday), "--collect"], opener=FakeBatch()) == 0
    ledger = json.loads((tuesday / "ledger.json").read_text())
    assert sum(ledger["months"].values()) == generate.cost_microdollars(900, 200)
    cache = json.loads((tuesday / "cache.json").read_text())
    assert cache["119-s-2"]["rendering"]["plain_english"].startswith("The bill provides $70 billion")

    assert generate.main([str(bills), "--out", str(tuesday)], opener=FakeBatch()) == 0
    assert json.loads((tuesday / "manifest.json").read_text())["to_generate"] == []
