"""FEC's closed cycles: the committee files for every cycle before the current one.

Run from the repo root (the monthly workflow does):

    python3 -m fec.closed_cycles 2026

The career marks need a member's committee money back to their
first race: candidate and committee masters, linkages, and pas2,
which carries committee gifts and outside spending (24E, 24A).

Gifts earmarked through AIPAC sit only in the individual-gift
file, as the recipient's 15E rows and AIPAC's own 24T rows, so
that file is fetched from 2022, AIPAC PAC's first cycle. It runs
to tens of millions of rows a cycle, so only the rows naming
another committee are kept: earmarks, conduit passes and gifts
from PACs. Plain individual gifts and ActBlue and WinRed traffic
are left out; they never touch a mark.

Files land beside the current cycle's, at
{raw_dir}/{cycle}/{key}/{file}, with their own manifest.
"""

import argparse
import json
import logging
import tempfile
import zipfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from fec.fetch_raw import RawFile, describe, download, fetch_one
from fec.files import FILES
from fec.seeds import named_committee_id

CLOSED_KEYS = ("cn", "cm", "ccl", "pas2", "indiv")
# The first cycle FEC's bulk data page offers for each file, read Dec 7, 2026;
# individual gifts from 2022, the first cycle of AIPAC's PAC.
FIRST_CYCLE = {"cn": 1980, "cm": 1980, "ccl": 2000, "pas2": 1980, "indiv": 2022}
MANIFEST = "closed-manifest.json"

# itcont.txt fields, counted from 0.
COMMITTEE_ID, ENTITY_TYPE, OTHER_ID = 0, 6, 15
# A fixed timestamp, so the same rows always make the same zip and the store keeps one copy.
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def closed_cycles(key: str, current: int) -> range:
    return range(FIRST_CYCLE[key], current, 2)


def fetch_closed(current: int, raw_dir: Path) -> list[RawFile]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_files = [
        fetch_closed_file(key, cycle, raw_dir)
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


def fetch_closed_file(key: str, cycle: int, raw_dir: Path) -> RawFile:
    if key == "indiv":
        return fetch_committee_named_gifts(cycle, raw_dir)
    return fetch_one(key, cycle, raw_dir)


def fetch_committee_named_gifts(cycle: int, raw_dir: Path) -> RawFile:
    """The cycle's individual-gift rows that name another committee, zipped as our own file."""
    fec_file = FILES["indiv"]
    target = raw_dir / str(cycle) / "indiv" / fec_file.inner_name
    target.parent.mkdir(parents=True, exist_ok=True)
    platforms = {named_committee_id("actblue").encode(), named_committee_id("winred").encode()}
    # Rows are read straight out of FEC's zip: unzipped, a cycle runs past 10 GB.
    with tempfile.TemporaryDirectory(dir=raw_dir) as temp:
        fec_zip = download(fec_file.url(cycle), Path(temp) / fec_file.zip_name(cycle))
        with (
            zipfile.ZipFile(fec_zip) as archive,
            archive.open(fec_file.inner_name) as rows,
            target.open("wb") as kept,
        ):
            kept.writelines(row for row in rows if names_another_committee(row, platforms))
    zip_path = target.with_name(f"committee-named-{fec_file.zip_name(cycle)}")
    zip_deterministically(target, zip_path)
    return describe("indiv", fec_file.url(cycle), target, raw_dir, zip_path)


def names_another_committee(row: bytes, platforms: set[bytes]) -> bool:
    fields = row.split(b"|")
    if fields[COMMITTEE_ID] in platforms or fields[OTHER_ID] in platforms:
        return False
    return fields[OTHER_ID].startswith(b"C") or fields[ENTITY_TYPE] not in (b"IND", b"")


def zip_deterministically(path: Path, zip_path: Path) -> None:
    info = zipfile.ZipInfo(path.name, date_time=ZIP_TIMESTAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    with (
        zipfile.ZipFile(zip_path, "w") as archive,
        path.open("rb") as file,
        archive.open(info, "w", force_zip64=True) as entry,
    ):
        while chunk := file.read(1 << 20):
            entry.write(chunk)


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
