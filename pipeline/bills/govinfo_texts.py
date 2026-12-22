"""Bill texts from GovInfo's bulk BILLS files, for every bill of the sitting Congress.

GovInfo publishes one zip per Congress, session and bill type, holding one XML file per printing
of each bill (https://www.govinfo.gov/bulkdata/BILLS/119/2/hr/BILLS-119-2-hr.zip, with
BILLS-119hr1ih.xml inside). No key is needed, and sixteen downloads cover a Congress — where the
Bill Status files (bills.govinfo) carry what CRS and the clerks say about a bill, these carry the
bill's own words, the fallback source PLAIN_ENGLISH.md names for a bill with no CRS summary.

Each zip is stored as it is downloaded and unpacked beside it for the build to read. The zips run
to about 156 MB a Congress (Dec 21, 2026), in line with the Bill Status zips the fetch already
stores; the build keeps one printing per bill (bills.billtext.newest).
"""

import logging
import urllib.request
from pathlib import Path

from bills.billtext import AmendmentPrinting, read_bill_text
from bills.keys import TYPES
from votes.congress import sessions_begun
from votes.files import fetch, unpack

KEY = "govinfo_bill_texts"
BULK = "https://www.govinfo.gov/bulkdata/BILLS"
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"
TIMEOUT = 300  # seconds: the House bills zip runs to tens of megabytes


def zip_url(congress: int, session: int, bill_type: str) -> str:
    return f"{BULK}/{congress}/{session}/{bill_type}/BILLS-{congress}-{session}-{bill_type}.zip"


def file_url(congress: int, session: int, bill_type: str, file_name: str) -> str:
    return f"{BULK}/{congress}/{session}/{bill_type}/{file_name}"


def get(url: str) -> bytes | None:
    return fetch(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), TIMEOUT)


def fetch_congress(congress: int, folder: Path, today) -> list[tuple[str, Path]]:
    """Each begun session's zip for each bill type saved into the folder and unpacked;
    (address, zip) for each. Every file is read once here, so a file the reader can't make
    sense of stops the fetch by name, and the log shows how many bills carry a text."""
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for session, _year in sessions_begun(congress, today):
        for bill_type in TYPES:
            url = zip_url(congress, session, bill_type)
            archive = folder / str(session) / f"{bill_type}.zip"
            archive.parent.mkdir(parents=True, exist_ok=True)
            body = get(url)
            if body is None:
                raise FileNotFoundError(f"{url}: GovInfo has no such file")
            archive.write_bytes(body)
            unpack(archive)
            log_coverage(url, session, sorted((folder / str(session) / bill_type).glob("BILLS-*.xml")))
            saved.append((url, archive))
    return saved


def log_coverage(url: str, session: int, paths: list[Path]) -> None:
    bills = set()
    printings = 0
    for path in paths:
        try:
            bills.add(read_bill_text(path.name, path.read_bytes(), session).key)
            printings += 1
        except AmendmentPrinting:
            continue  # an amendment printing rides the zip; it is not one of the bill's texts
        except (ValueError, KeyError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    logging.info(f"{url}: {len(bills):,} bills, {printings:,} printings")


def read_saved(raw_dir: Path) -> list[tuple[int, str, bytes, str]]:
    """Every bill text file saved: its session, file name, bytes and address on GovInfo."""
    saved = []
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/*/*/BILLS-*.xml")):
        congress_part, session_part, type_part = path.parent.parent.parent.name, path.parent.parent.name, path.parent.name
        saved.append(
            (
                int(session_part),
                path.name,
                path.read_bytes(),
                file_url(int(congress_part), int(session_part), type_part, path.name),
            )
        )
    return saved
