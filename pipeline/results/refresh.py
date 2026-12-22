"""Refresh the pinned general results if Call the Map's file has changed.

Run from the repo root:

    python3 -m results.refresh 2026

The races file is downloaded with Call the Map's manifest and
checked against the checksum listed there. If it matches the one
in the pin's SOURCE.md, nothing changes. If it differs, the pin
is replaced, SOURCE.md is rewritten, and the refresh is committed
and pushed, as fec.refresh does for the FEC's files.
"""

import csv
import logging
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from fec.fetch_raw import fetch_call_the_map
from fec.refresh import REPO_ROOT, commit, pinned_fingerprint
from results.files import FILES, ResultFile


def source_note(result_file: ResultFile, cycle: int, rows: int, sha256: str) -> str:
    return f"""# {result_file.title}, {cycle} cycle

Source: {result_file.url(cycle)}
(stored here unmodified)
Downloaded: {datetime.now().astimezone().isoformat(timespec="seconds")}
Rows: {rows:,}
SHA-256: {sha256}

Published by Call the Map under CC BY 4.0. The checksum above
matches the publisher's own manifest. The counts are the states'
published figures, unofficial until each state certifies.
"""


def refresh(cycle: int, repo_root: Path = REPO_ROOT) -> None:
    general = FILES["general"]
    pinned = repo_root / general.pinned_path(cycle)
    note_path = pinned.parent / "SOURCE.md"
    old = pinned_fingerprint(note_path)

    with tempfile.TemporaryDirectory() as temp:
        races, _manifest = fetch_call_the_map(cycle, Path(temp))
        if races.sha256 == old:
            logging.info(f"{general.title} {cycle}: unchanged ({races.sha256[:8]}...)")
            return
        fresh = Path(temp) / races.path
        with fresh.open(encoding="utf-8", newline="") as file:
            rows = sum(1 for _ in csv.DictReader(file))
        pinned.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fresh, pinned)

    note_path.write_text(source_note(general, cycle, rows, races.sha256))
    was = f"{old[:8]}..." if old else "no pin"
    change = f"{was} -> {races.sha256[:8]}..."
    logging.info(f"{general.title} {cycle}: changed ({change})")
    commit([pinned, note_path], f"data: refresh {cycle} {general.title.lower()} ({change})")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    refresh(int(sys.argv[1]))


if __name__ == "__main__":
    main()
