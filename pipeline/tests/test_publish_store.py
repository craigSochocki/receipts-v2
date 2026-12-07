import json
import os
import threading
import time
import uuid
from datetime import date

import pytest

from publish.canonical import ScreenFile, canonical
from publish.snapshot import SnapshotPlan, plan
from publish.store import (
    JSON,
    LocalStore,
    R2Store,
    SnapshotExists,
    UploadFailed,
    publish_snapshot,
)

FILES = [
    ScreenFile("story.json", canonical({"placeholder": "story"})),
    ScreenFile("donors/C00123456.json", canonical({"placeholder": "donor"})),
]


def sample_plan(changed: bool = False) -> SnapshotPlan:
    files = FILES + [ScreenFile("donors/C00000001.json", b"{}")] if changed else FILES
    return plan("2026-12-07", files, date(2026, 3, 31), {}, frozenset())


class RecordingStore:
    def __init__(self, inner: LocalStore) -> None:
        self.inner = inner
        self.order: list[str] = []

    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        self.order.append(key)
        return self.inner.put_once(key, data, content_type)

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.order.append(key)
        self.inner.put(key, data, content_type)

    def get(self, key: str) -> bytes | None:
        return self.inner.get(key)

    def keys(self, prefix: str) -> set[str]:
        return self.inner.keys(prefix)


class FailingAfter(RecordingStore):
    def __init__(self, inner: LocalStore, puts: int) -> None:
        super().__init__(inner)
        self.puts = puts

    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        if len(self.order) >= self.puts:
            raise ConnectionError("network went away")
        return super().put_once(key, data, content_type)


def test_existing_blob_is_skipped_not_overwritten(tmp_path):
    store = LocalStore(tmp_path)
    assert store.put_once("blobs/a.json", b"1", JSON) is True
    assert store.put_once("blobs/a.json", b"2", JSON) is False and store.get("blobs/a.json") == b"1"


def test_keys_lists_by_prefix(tmp_path):
    store = LocalStore(tmp_path)
    store.put_once("snapshots/2026-12-07.json", b"{}", JSON)
    store.put_once("blobs/a.json", b"{}", JSON)
    assert store.keys("snapshots/") == {"snapshots/2026-12-07.json"}


def test_a_key_cannot_leave_the_store(tmp_path):
    with pytest.raises(ValueError, match="outside"):
        LocalStore(tmp_path / "store").put_once("../escape.json", b"{}", JSON)


def test_root_is_written_after_every_blob(tmp_path):
    store = RecordingStore(LocalStore(tmp_path))
    publish_snapshot(store, sample_plan())
    last_blob = max(i for i, key in enumerate(store.order) if key.startswith("blobs/"))
    assert store.order.index("snapshots/2026-12-07.json") > last_blob
    assert store.order[-1] == "latest.json"
    assert json.loads(store.get("latest.json") or b"") == {"snapshot": "2026-12-07"}


class CountingConcurrency(RecordingStore):
    def __init__(self, inner: LocalStore) -> None:
        super().__init__(inner)
        self.lock = threading.Lock()
        self.in_flight = 0
        self.most_in_flight = 0

    def put_once(self, key: str, data: bytes, content_type: str) -> bool:
        with self.lock:
            self.in_flight += 1
            self.most_in_flight = max(self.most_in_flight, self.in_flight)
        time.sleep(0.01)
        with self.lock:
            self.in_flight -= 1
        return super().put_once(key, data, content_type)


def test_blobs_upload_side_by_side(tmp_path):
    files = [ScreenFile(f"donors/C{n:08d}.json", canonical({"n": n})) for n in range(50)]
    store = CountingConcurrency(LocalStore(tmp_path))
    publish_snapshot(store, plan("2026-12-07", FILES + files, None, {}, frozenset()))
    assert store.most_in_flight > 1
    assert json.loads(store.get("latest.json") or b"") == {"snapshot": "2026-12-07"}


def test_failure_mid_upload_leaves_no_snapshot(tmp_path):
    store = FailingAfter(LocalStore(tmp_path), puts=2)
    with pytest.raises(UploadFailed):
        publish_snapshot(store, sample_plan())
    assert store.get("snapshots/2026-12-07.json") is None and store.get("latest.json") is None


def test_rerun_after_failure_completes(tmp_path):
    store = LocalStore(tmp_path)
    with pytest.raises(UploadFailed):
        publish_snapshot(FailingAfter(store, puts=2), sample_plan())
    publish_snapshot(store, sample_plan())
    assert json.loads(store.get("latest.json") or b"")["snapshot"] == "2026-12-07"


def test_rerun_of_the_same_snapshot_is_harmless(tmp_path):
    store = LocalStore(tmp_path)
    publish_snapshot(store, sample_plan())
    publish_snapshot(store, sample_plan())
    assert store.keys("snapshots/") == {"snapshots/2026-12-07.json"}


def test_reusing_a_snapshot_id_is_refused(tmp_path):
    store = LocalStore(tmp_path)
    publish_snapshot(store, sample_plan())
    with pytest.raises(SnapshotExists):
        publish_snapshot(store, sample_plan(changed=True))
    assert store.get("snapshots/2026-12-07.json") == sample_plan().root


R2_VARIABLES = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")


@pytest.mark.r2
@pytest.mark.skipif(not all(map(os.environ.get, R2_VARIABLES)), reason="R2_* variables not set")
def test_r2_writes_once_and_reads_back():
    store = R2Store(*(os.environ[name] for name in R2_VARIABLES))
    key = f"test/{uuid.uuid4()}.json"
    assert store.put_once(key, b"1", JSON) is True
    assert store.put_once(key, b"2", JSON) is False
    assert store.get(key) == b"1" and key in store.keys("test/")
    assert store.get(f"test/{uuid.uuid4()}.json") is None
