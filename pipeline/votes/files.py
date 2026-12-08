"""Fetching vote files politely in parallel, and packing a folder of them into one zip.

A chamber's year or session is thousands of small XML files. Each folder is stored as one zip, so the
nightly manifest and the bucket hold one object per folder, not one per roll call.
"""

import logging
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WORKERS = 6
TRIES = 3
# A fixed time inside the zip, so the same files always pack to the same bytes and checksum.
PACKED_AT = (2017, 1, 1, 0, 0, 0)


def fetch(url: str) -> bytes | None:
    """The file, or None when the publisher has no such file. A server error is tried again."""
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return bytes(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code < 500 or attempt == TRIES:
                raise
        except urllib.error.URLError:
            if attempt == TRIES:
                raise
        logging.warning(f"{url}: try {attempt} failed, trying again")
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def fetch_all[T](items: Iterable[T], save: Callable[[T], Path]) -> list[Path]:
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(save, items))


def pack(folder: Path) -> Path:
    """The folder's XML files in one zip beside it, the same bytes for the same files."""
    target = folder.with_suffix(".zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.glob("*.xml")):
            archive.writestr(zipfile.ZipInfo(path.name, PACKED_AT), path.read_bytes(), zipfile.ZIP_DEFLATED)
    return target


def unpack(archive_path: Path) -> Path:
    folder = archive_path.with_suffix("")
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        archive.extractall(folder)
    return folder


def unpacked_count(archive_path: Path) -> int:
    with zipfile.ZipFile(archive_path) as archive:
        return len(archive.namelist())
