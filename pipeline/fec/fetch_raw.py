"""Fetch raw FEC files for one cycle into a folder, with a checksum manifest.

Run from the repo root:

    python3 -m fec.fetch_raw 2026 cn cm ccl webl committee_summary pas2 oth indiv ie callthemap legislators house_votes

house_votes fetches the House Clerk's newest roll calls of the year, one XML file each.
callthemap fetches Call the Map's races file and its manifest, and
fails the run if the races file's SHA-256 isn't the one listed.
legislators fetches the congress-legislators rosters of members now
serving and members who have left. oth keeps only committees'
refunds to other committees (fec.kept_rows).

Files land at {raw_dir}/{cycle}/{key}/{file}, the same layout as
data/fec/, and {raw_dir}/manifest.json records each file's source,
SHA-256, line count and size. A zipped file's zip is kept beside it,
as FEC served it, with its own checksum, so the publish can store
the download in R2. Nothing is committed: pinning files in git stays
fec.refresh's job.
"""

import argparse
import json
import logging
import shutil
import tempfile
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

from fec.files import DIRECT_FILES, FILES, FecFile
from fec.refresh import download_inner, fingerprint
from results.files import FILES as RESULT_FILES
from results.files import LEGISLATORS, ROSTER_FILES
from votes import house

# The skeleton fetches a small window; the full 115th-on history comes with the votes build's Task 1.
HOUSE_ROLLS_FETCHED = 25

CALL_THE_MAP = "callthemap"
# The committee-to-committee file, kept only for its refunds to committees.
REFUNDS_KEY = "oth"


@dataclass(frozen=True)
class RawFile:
    key: str
    url: str
    path: str  # relative to the raw folder
    sha256: str
    rows: int  # lines in the file, a header line included
    bytes: int
    zip_path: str | None = None  # the zip as downloaded; None for files FEC serves unzipped
    zip_sha256: str | None = None
    zip_bytes: int | None = None


class ChecksumMismatch(Exception):
    """A download disagrees with the checksum its publisher listed for it."""


def fetch_raw(keys: list[str], cycle: int, raw_dir: Path) -> list[RawFile]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_files = [raw_file for key in keys for raw_file in fetch_key(key, cycle, raw_dir)]
    write_manifest(raw_dir, cycle, raw_files)
    return raw_files


def fetch_key(key: str, cycle: int, raw_dir: Path) -> list[RawFile]:
    if key == CALL_THE_MAP:
        return fetch_call_the_map(cycle, raw_dir)
    if key == house.KEY:
        paths = house.fetch_latest(cycle, raw_dir, HOUSE_ROLLS_FETCHED, date.today())
        return [describe(key, house_url(path), path, raw_dir) for path in paths]
    if key == LEGISLATORS.key:
        return [
            describe(key, roster.url(), download(roster.url(), raw_dir / str(cycle) / key / roster.file_name), raw_dir)
            for roster in ROSTER_FILES
        ]
    if key == REFUNDS_KEY:
        # Imported here: fec.kept_rows builds on this module.
        from fec.kept_rows import fetch_kept_rows

        return [fetch_kept_rows(key, cycle, raw_dir)]
    return [fetch_one(key, cycle, raw_dir)]


def fetch_one(key: str, cycle: int, raw_dir: Path) -> RawFile:
    if key in FILES:
        path, zip_path = fetch_zipped(FILES[key], cycle, raw_dir)
        return describe(key, FILES[key].url(cycle), path, raw_dir, zip_path)
    url = DIRECT_FILES[key].url(cycle)
    target = raw_dir / str(cycle) / key / DIRECT_FILES[key].file_name
    return describe(key, url, download(url, target), raw_dir)


def fetch_call_the_map(cycle: int, raw_dir: Path) -> list[RawFile]:
    """The races file and Call the Map's own manifest, checked against each other.

    Call the Map can publish between the two downloads, so a
    mismatch is fetched once more before it fails.
    """
    races = RESULT_FILES["general"]
    races_url, manifest_url = races.url(cycle), races.manifest_url(cycle)
    folder = raw_dir / str(cycle) / CALL_THE_MAP
    for attempt in (1, 2):
        manifest_path = download(manifest_url, folder / "manifest.json")
        races_path = download(races_url, folder / races.file_name)
        listed = listed_sha256(manifest_path, races.file_name)
        fetched = fingerprint(races_path)
        if listed == fetched:
            return [
                describe(CALL_THE_MAP, races_url, races_path, raw_dir),
                describe(f"{CALL_THE_MAP}_manifest", manifest_url, manifest_path, raw_dir),
            ]
        logging.warning(f"Call the Map try {attempt}: races is {fetched}, its manifest lists {listed}")
    raise ChecksumMismatch(
        f"{races.file_name} is {fetched} but Call the Map's manifest lists {listed}"
    )


def house_url(path: Path) -> str:
    return house.roll_url(int(path.parent.name), int(path.stem.removeprefix("roll")))


def listed_sha256(manifest_path: Path, file_name: str) -> str:
    files = json.loads(manifest_path.read_text())["files"]
    [entry] = [entry for entry in files if entry["path"] == file_name]
    return str(entry["sha256"])


def describe(
    key: str, url: str, path: Path, raw_dir: Path, zip_path: Path | None = None
) -> RawFile:
    raw_file = RawFile(
        key=key,
        url=url,
        path=path.relative_to(raw_dir).as_posix(),
        sha256=fingerprint(path),
        rows=sum(1 for _ in path.open("rb")),
        bytes=path.stat().st_size,
        zip_path=zip_path.relative_to(raw_dir).as_posix() if zip_path else None,
        zip_sha256=fingerprint(zip_path) if zip_path else None,
        zip_bytes=zip_path.stat().st_size if zip_path else None,
    )
    logging.info(f"{raw_file.path}: {raw_file.rows:,} lines, {raw_file.sha256[:8]}...")
    return raw_file


def fetch_zipped(fec_file: FecFile, cycle: int, raw_dir: Path) -> tuple[Path, Path]:
    """The extracted file and the zip it came in, side by side."""
    target = raw_dir / str(cycle) / fec_file.key / fec_file.inner_name
    zip_target = target.with_name(fec_file.zip_name(cycle))
    target.parent.mkdir(parents=True, exist_ok=True)
    # The temp folder sits inside raw_dir so each move is a rename.
    with tempfile.TemporaryDirectory(dir=raw_dir) as temp:
        shutil.move(download_inner(fec_file, cycle, Path(temp)), target)
        shutil.move(Path(temp) / fec_file.zip_name(cycle), zip_target)
    return target, zip_target


def download(url: str, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as response, target.open("wb") as file:
        shutil.copyfileobj(response, file)
    return target


def write_manifest(raw_dir: Path, cycle: int, raw_files: list[RawFile]) -> None:
    manifest = {
        "cycle": cycle,
        "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": [asdict(raw_file) for raw_file in raw_files],
    }
    (raw_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Fetch raw FEC files with a checksum manifest.")
    parser.add_argument("cycle", type=int)
    parser.add_argument("keys", nargs="+", choices=[*FILES, *DIRECT_FILES, CALL_THE_MAP, LEGISLATORS.key, house.KEY])
    parser.add_argument("--raw-dir", type=Path, default=Path("pipeline/.raw"))
    args = parser.parse_args()
    fetch_raw(args.keys, args.cycle, args.raw_dir)


if __name__ == "__main__":
    main()
