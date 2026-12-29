"""Fetching vote files politely, one at a time, and packing a folder of them into one zip.

A chamber's year or session is hundreds of small XML files. Each folder is stored as one zip, so the
nightly manifest and the bucket hold one object per folder, not one per roll call.

The House Clerk's site answers a burst of requests with 403 Forbidden (seen Dec 8, 2026, with six at
once), so files are fetched one after another, and a 403 or 429 waits a while before trying again.
"""

import http.client
import logging
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path

TRIES = 3
PAUSE = 0.1  # seconds between files
THROTTLED = (403, 429)
THROTTLE_WAIT = 30  # seconds, times the try number
# What fetch raises when a publisher can't be reached or drops the download. HTTPError is a URLError.
CONNECTION_FAILURES = (
    urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead
)
# A fixed time inside the zip, so the same files always pack to the same bytes and checksum.
PACKED_AT = (2017, 1, 1, 0, 0, 0)


def fetch(url: str | urllib.request.Request, timeout: float = 60) -> bytes | None:
    """The file, or None when the publisher has no such file. A server error, a timeout or a
    download cut off partway is tried again.

    A request with headers (an API key, say) logs only its address.
    """
    name = url if isinstance(url, str) else url.full_url
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return bytes(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            throttled = error.code in THROTTLED
            if (error.code < 500 and not throttled) or attempt == TRIES:
                raise
            if throttled:
                logging.warning(f"{name}: {error.code} on try {attempt}, waiting before the next")
                time.sleep(THROTTLE_WAIT * attempt)
                continue
        except CONNECTION_FAILURES:
            # A read that stalls past the timeout raises TimeoutError, not URLError. A read the publisher
            # cuts off raises ConnectionError or IncompleteRead (GovInfo's bill zips, Dec 24, 2026).
            if attempt == TRIES:
                raise
        logging.warning(f"{name}: try {attempt} failed, trying again")
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def refused(error: Exception) -> bool:
    """True when the publisher answered and turned the request down, which trying later won't fix."""
    return isinstance(error, urllib.error.HTTPError) and error.code < 500


def fetch_each[T](items: Iterable[T], save: Callable[[T], Path]) -> list[Path]:
    saved = []
    for item in items:
        saved.append(save(item))
        time.sleep(PAUSE)
    return saved


def pack(folder: Path, pattern: str = "*.xml") -> Path:
    """The folder's files in one zip beside it, the same bytes for the same files."""
    target = folder.with_suffix(".zip")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.glob(pattern)):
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
