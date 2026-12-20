import hashlib
import io
import json
import logging
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pytest

from explainers.publish_screen import main as build_screen
from model.published import PUBLISHED
from publish.__main__ import main, publish_archive
from publish.canonical import digest, file_digest
from publish.snapshot import find_shard
from publish.store import LocalStore, ObjectDiffers


def zipped(name: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, text)
    return buffer.getvalue()


@pytest.fixture
def raw_dir(tmp_path: Path) -> Path:
    """A fetched night: one zipped file kept beside its zip, one file FEC serves unzipped."""
    raw = tmp_path / "raw"
    (raw / "2026/cn").mkdir(parents=True)
    (raw / "2026/committee_summary").mkdir(parents=True)
    text, archive, summary = (
        "H6XX01001|PLACEHOLDER\n",
        zipped("cn.txt", "H6XX01001|PLACEHOLDER\n"),
        b"a,b\n",
    )
    (raw / "2026/cn/cn.txt").write_text(text)
    (raw / "2026/cn/cn26.zip").write_bytes(archive)
    (raw / "2026/committee_summary/committee_summary_2026.csv").write_bytes(summary)
    sha = lambda data: hashlib.sha256(data).hexdigest()
    files = [
        {
            "key": "cn",
            "path": "2026/cn/cn.txt",
            "sha256": sha(text.encode()),
            "zip_path": "2026/cn/cn26.zip",
            "zip_sha256": sha(archive),
        },
        {
            "key": "committee_summary",
            "path": "2026/committee_summary/committee_summary_2026.csv",
            "sha256": sha(summary),
            "zip_path": None,
            "zip_sha256": None,
        },
    ]
    (raw / "manifest.json").write_text(json.dumps({"cycle": 2026, "files": files}))
    return raw


def run(capsys, *argv: str) -> str:
    main(list(argv))
    return capsys.readouterr().out.strip()


def build_explainers_screen(tmp_path: Path, published: str) -> None:
    """The nightly's post-collect step, on no bills: explainers_screen.parquet is the one
    screen Parquet dbt doesn't write, so a screens publish needs it built first."""
    bills = tmp_path / "bills.json"
    bills.write_text("[]")
    build_screen([str(bills), "--run", str(tmp_path / "run"), "--out", published])


def test_raw_picks_todays_snapshot_id_and_stores_each_download(capsys, tmp_path, raw_dir):
    bucket = tmp_path / "bucket"
    snapshot = run(capsys, "raw", "--store", f"local:{bucket}", "--raw-dir", str(raw_dir))
    assert snapshot == datetime.now(UTC).date().isoformat()
    store = LocalStore(bucket)
    assert {Path(key).suffix for key in store.keys("raw/")} == {".zip", ".csv"}
    assert store.get(f"manifests/{snapshot}.json") == (raw_dir / "manifest.json").read_bytes()


def test_same_zip_two_nights_is_stored_once(capsys, tmp_path, raw_dir):
    bucket = f"local:{tmp_path / 'bucket'}"
    run(capsys, "raw", "--store", bucket, "--raw-dir", str(raw_dir), "--snapshot", "2026-12-07")
    run(capsys, "raw", "--store", bucket, "--raw-dir", str(raw_dir), "--snapshot", "2026-12-08")
    store = LocalStore(tmp_path / "bucket")
    assert len(store.keys("raw/")) == 2 and len(store.keys("manifests/")) == 2


def test_a_second_run_the_same_day_gets_the_next_id(capsys, tmp_path, raw_dir):
    bucket = f"local:{tmp_path / 'bucket'}"
    first = run(capsys, "raw", "--store", bucket, "--raw-dir", str(raw_dir))
    assert run(capsys, "raw", "--store", bucket, "--raw-dir", str(raw_dir)) == f"{first}.2"


def test_a_download_that_no_longer_matches_its_checksum_is_refused(capsys, tmp_path, raw_dir):
    (raw_dir / "2026/cn/cn26.zip").write_bytes(b"truncated")
    with pytest.raises(SystemExit, match="checksum"):
        main(["raw", "--store", f"local:{tmp_path / 'bucket'}", "--raw-dir", str(raw_dir)])


def test_another_nights_manifest_under_the_same_id_is_refused(capsys, tmp_path, raw_dir):
    bucket = f"local:{tmp_path / 'bucket'}"
    run(capsys, "raw", "--store", bucket, "--raw-dir", str(raw_dir), "--snapshot", "2026-12-07")
    (raw_dir / "manifest.json").write_text(json.dumps({"cycle": 2026, "files": []}))
    with pytest.raises(ObjectDiffers):
        main(["raw", "--store", bucket, "--raw-dir", str(raw_dir), "--snapshot", "2026-12-07"])


def test_r2_without_its_variables_says_which_are_missing(monkeypatch, raw_dir):
    for name in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="R2_ACCOUNT_ID"):
        main(["raw", "--store", "r2", "--raw-dir", str(raw_dir)])


def test_a_malformed_snapshot_id_is_refused(raw_dir):
    with pytest.raises(SystemExit):
        main(["raw", "--store", "local:x", "--raw-dir", str(raw_dir), "--snapshot", "../2026"])


@pytest.mark.dbt
def test_archive_lists_every_published_table(capsys, tmp_path, built):
    bucket = f"local:{tmp_path / 'bucket'}"
    out = run(
        capsys,
        "archive",
        "--store",
        bucket,
        "--snapshot",
        "2026-12-07",
        "--out-dir",
        str(built / "published"),
    )
    assert set(json.loads(out)) == set(PUBLISHED)
    assert LocalStore(tmp_path / "bucket").keys("archive/2026-12-07/") == {
        f"archive/2026-12-07/{table}.parquet" for table in PUBLISHED
    }


def write_built_table(path: Path, rows: list[tuple]) -> None:
    connection = duckdb.connect()
    connection.execute("create table built (bill_key varchar, amount bigint)")
    if rows:
        connection.executemany("insert into built values (?, ?)", rows)
    connection.execute(f"copy built to '{path}' (format parquet)")


def stored_row_count(path: Path) -> int:
    count = duckdb.connect().execute("select count(*) from read_parquet(?)", [str(path)]).fetchone()
    assert count is not None
    return count[0]


def test_archive_stores_an_empty_table_without_its_placeholder_row(tmp_path):
    """dbt-duckdb writes an empty table as one all-null row; the archive stores it empty.

    A real single row, even one with a null in it, is stored as built.
    """
    out_dir = tmp_path / "published"
    out_dir.mkdir()
    for table in PUBLISHED:
        rows = []
        if table == "bill_details":
            rows = [(None, None)]
        if table == "bills":
            rows = [("119-hr-1", 5)]
        write_built_table(out_dir / f"{table}.parquet", rows)
    archive = publish_archive(LocalStore(tmp_path / "bucket"), out_dir, "2026-12-07")
    assert set(archive) == set(PUBLISHED)
    stored = tmp_path / "bucket" / "archive" / "2026-12-07"
    assert stored_row_count(stored / "bill_details.parquet") == 0
    assert stored_row_count(stored / "bills.parquet") == 1
    assert archive["bills"] == file_digest(out_dir / "bills.parquet")


@pytest.mark.dbt
def test_screens_publish_a_snapshot_a_reader_can_follow(capsys, tmp_path, built):
    bucket, published = f"local:{tmp_path / 'bucket'}", str(built / "published")
    build_explainers_screen(tmp_path, published)
    archive = tmp_path / "archive.json"
    archive.write_text(
        run(
            capsys, "archive", "--store", bucket, "--snapshot", "2026-12-07", "--out-dir", published
        )
    )
    run(
        capsys,
        "screens",
        "--store",
        bucket,
        "--snapshot",
        "2026-12-07",
        "--out-dir",
        published,
        "--archive",
        str(archive),
    )
    store = LocalStore(tmp_path / "bucket")
    assert json.loads(store.get("latest.json") or b"") == {"snapshot": "2026-12-07"}
    root = json.loads(store.get("snapshots/2026-12-07.json") or b"")
    assert root["archive"] == json.loads(archive.read_text())
    shard = json.loads(
        store.get(f"blobs/{root['shards'][find_shard('story.json', root['shards'])]}.json") or b""
    )
    story = store.get(f"blobs/{shard['story.json']}.json") or b""
    assert digest(story) == shard["story.json"] and json.loads(story)["schema"] == "story/2"


@pytest.mark.dbt
def test_an_unchanged_night_uploads_only_a_new_root(capsys, caplog, tmp_path, built):
    caplog.set_level(logging.INFO)
    bucket, published = f"local:{tmp_path / 'bucket'}", str(built / "published")
    build_explainers_screen(tmp_path, published)
    archive = tmp_path / "archive.json"
    for snapshot in ("2026-12-07", "2026-12-08"):
        archive.write_text(
            run(
                capsys, "archive", "--store", bucket, "--snapshot", snapshot, "--out-dir", published
            )
        )
        blobs_before = LocalStore(tmp_path / "bucket").keys("blobs/")
        run(
            capsys,
            "screens",
            "--store",
            bucket,
            "--snapshot",
            snapshot,
            "--out-dir",
            published,
            "--archive",
            str(archive),
        )
    assert LocalStore(tmp_path / "bucket").keys("blobs/") == blobs_before
    assert "checked 0 of" in caplog.text  # the second night rechecks nothing
    assert LocalStore(tmp_path / "bucket").keys("snapshots/") == {
        "snapshots/2026-12-07.json",
        "snapshots/2026-12-08.json",
    }


@pytest.mark.dbt
def test_a_dry_run_reads_the_real_bucket_and_never_writes_to_it(capsys, caplog, tmp_path, built):
    caplog.set_level(logging.INFO)
    published = str(built / "published")
    build_explainers_screen(tmp_path, published)
    real, dry = tmp_path / "real", tmp_path / "dry"
    archive = tmp_path / "archive.json"

    def publish(snapshot: str, *stores: str) -> None:
        run(
            capsys,
            "screens",
            *stores,
            "--snapshot",
            snapshot,
            "--out-dir",
            published,
            "--archive",
            str(archive),
        )

    archive.write_text(
        run(
            capsys,
            "archive",
            "--store",
            f"local:{real}",
            "--snapshot",
            "2026-12-07",
            "--out-dir",
            published,
        )
    )
    publish("2026-12-07", "--store", f"local:{real}")
    real_keys = LocalStore(real).keys("")
    caplog.clear()

    publish("2026-12-08", "--store", f"local:{dry}", "--previous-store", f"local:{real}")

    assert LocalStore(real).keys("") == real_keys
    assert "checked 0 of" in caplog.text
    assert LocalStore(dry).keys("blobs/") == set()  # nothing changed, so nothing is copied
    assert LocalStore(dry).keys("snapshots/") == {"snapshots/2026-12-08.json"}
