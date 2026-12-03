"""Refresh one pinned FEC bulk file if the FEC's copy has changed.

Run from the repo root:

    python3 -m fec.refresh cm 2026

The file's zip is downloaded to a temp folder and the file inside
is fingerprinted (SHA-256). If the fingerprint matches the one in
the pinned file's SOURCE.md, nothing changes. If it differs, the
pinned file is replaced, SOURCE.md is rewritten, and the refresh
is committed and pushed. A file with no pin yet is pinned fresh.
"""

import hashlib
import logging
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from fec.files import FILES, FecFile

REPO_ROOT = Path(__file__).parent.parent


def fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        # Read in 1 MiB chunks: any file size hashes in the same small memory.
        for chunk in iter(lambda: file.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pinned_fingerprint(source_note: Path) -> str | None:
    if not source_note.exists():
        return None
    for line in source_note.read_text().splitlines():
        if line.startswith("SHA-256:"):
            return line.split(":", 1)[1].strip()
    return None


def download_inner(fec_file: FecFile, cycle: int, folder: Path) -> Path:
    zip_path = folder / fec_file.zip_name(cycle)
    with urllib.request.urlopen(fec_file.url(cycle)) as response:
        with zip_path.open("wb") as file:
            # copyfileobj streams the download to disk in chunks, never whole in memory.
            shutil.copyfileobj(response, file)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extract(fec_file.inner_name, folder)
    return folder / fec_file.inner_name


def source_note(fec_file: FecFile, cycle: int, rows: int, sha256: str) -> str:
    return f"""# {fec_file.title}, {cycle} cycle

Source: {fec_file.url(cycle)}
(the file `{fec_file.inner_name}` inside the zip, stored here unmodified)
Downloaded: {datetime.now().astimezone().isoformat(timespec="seconds")}
Rows: {rows:,}
SHA-256: {sha256}
"""


def commit(paths: list[Path], message: str) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=REPO_ROOT, check=True)

    git("add", *[str(path) for path in paths])
    git("commit", "-m", message)
    git("push")


def refresh(key: str, cycle: int) -> None:
    fec_file = FILES[key]
    pinned = REPO_ROOT / fec_file.pinned_path(cycle)
    note_path = pinned.parent / "SOURCE.md"
    old = pinned_fingerprint(note_path)

    with tempfile.TemporaryDirectory() as temp:
        fresh = download_inner(fec_file, cycle, Path(temp))
        new = fingerprint(fresh)
        if new == old:
            logging.info(f"{fec_file.title} {cycle}: unchanged ({new[:8]}...)")
            return
        rows = sum(1 for _ in fresh.open("rb"))
        pinned.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fresh, pinned)

    note_path.write_text(source_note(fec_file, cycle, rows, new))
    if old is None:
        message = f"data: pin the {cycle} {fec_file.title.lower()}"
        logging.info(f"{fec_file.title} {cycle}: pinned fresh ({new[:8]}...)")
    else:
        message = f"data: refresh {cycle} {fec_file.title.lower()} ({old[:8]}... -> {new[:8]}...)"
        logging.info(f"{fec_file.title} {cycle}: changed ({old[:8]}... -> {new[:8]}...)")
    commit([pinned, note_path], message)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    key, cycle = sys.argv[1], int(sys.argv[2])
    refresh(key, cycle)


if __name__ == "__main__":
    main()
