"""Fetch raw FEC files for one cycle into a folder, with a checksum manifest.

Run from the repo root:

    python3 -m fec.fetch_raw 2026 cn cm ccl webl committee_summary pas2 indiv --raw-dir pipeline/.raw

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
from datetime import datetime
from pathlib import Path

from fec.files import DIRECT_FILES, FILES, DirectFecFile, FecFile
from fec.refresh import download_inner, fingerprint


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


def fetch_raw(keys: list[str], cycle: int, raw_dir: Path) -> list[RawFile]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_files = [fetch_one(key, cycle, raw_dir) for key in keys]
    write_manifest(raw_dir, cycle, raw_files)
    return raw_files


def fetch_one(key: str, cycle: int, raw_dir: Path) -> RawFile:
    zip_path: Path | None = None
    if key in FILES:
        url = FILES[key].url(cycle)
        path, zip_path = fetch_zipped(FILES[key], cycle, raw_dir)
    else:
        url, path = DIRECT_FILES[key].url(cycle), fetch_direct(DIRECT_FILES[key], cycle, raw_dir)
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
    logging.info(f"{key} {cycle}: {raw_file.rows:,} lines, {raw_file.sha256[:8]}...")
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


def fetch_direct(fec_file: DirectFecFile, cycle: int, raw_dir: Path) -> Path:
    target = raw_dir / str(cycle) / fec_file.key / fec_file.file_name
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(fec_file.url(cycle)) as response, target.open("wb") as file:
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
    parser.add_argument("keys", nargs="+", choices=[*FILES, *DIRECT_FILES])
    parser.add_argument("--raw-dir", type=Path, default=Path("pipeline/.raw"))
    args = parser.parse_args()
    fetch_raw(args.keys, args.cycle, args.raw_dir)


if __name__ == "__main__":
    main()
