"""FEC's closed cycles: the committee files for every cycle before the current one.

Run from the repo root (the monthly workflow does):

    python3 -m fec.closed_cycles 2026

The career marks need a member's committee money back to their
first race. Only the small committee files are fetched: candidate
and committee masters, linkages, and pas2, which carries committee
gifts, outside spending (24E, 24A) and AIPAC's earmarks, filed by
AIPAC as conduit. Files land beside the current cycle's, at
{raw_dir}/{cycle}/{key}/{file}, with their own manifest.
"""

import argparse
import json
import logging
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from fec.fetch_raw import RawFile, fetch_one

CLOSED_KEYS = ("cn", "cm", "ccl", "pas2")
# The first cycle FEC's bulk data page offers for each file, read Dec 7, 2026.
FIRST_CYCLE = {"cn": 1980, "cm": 1980, "ccl": 2000, "pas2": 1980}
MANIFEST = "closed-manifest.json"


def closed_cycles(key: str, current: int) -> range:
    return range(FIRST_CYCLE[key], current, 2)


def fetch_closed(current: int, raw_dir: Path) -> list[RawFile]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_files = [
        fetch_one(key, cycle, raw_dir)
        for key in CLOSED_KEYS
        for cycle in closed_cycles(key, current)
    ]
    manifest = {
        "before_cycle": current,
        "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": [asdict(raw_file) for raw_file in raw_files],
    }
    (raw_dir / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    return raw_files


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(
        description="Fetch FEC's committee files for every closed cycle."
    )
    parser.add_argument("current_cycle", type=int)
    parser.add_argument("--raw-dir", type=Path, default=Path("pipeline/.raw"))
    args = parser.parse_args()
    fetch_closed(args.current_cycle, args.raw_dir)


if __name__ == "__main__":
    main()
