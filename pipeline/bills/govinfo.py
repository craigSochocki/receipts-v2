"""Bill details from GovInfo's bulk Bill Status files, for every bill of the sitting Congress.

GovInfo publishes one zip per Congress per bill type, holding one BILLSTATUS XML file per bill
(https://www.govinfo.gov/bulkdata/BILLSTATUS/{congress}/{type}/BILLSTATUS-{congress}-{type}.zip,
with BILLSTATUS-119hjres7.xml inside). No key is needed, and eight downloads cover a Congress, where
Congress.gov's API takes three calls per bill. The folder listing read Dec 8, 2026 showed files changed
the day before, though GovInfo doesn't publish how often it refreshes them. Files download from
/bulkdata/BILLSTATUS/..., the address the listing's own links give; /bulkdata/xml/... only lists a folder
and answered 500 for every file asked of it (PR 98's dry runs, Dec 8, 2026).

Each zip is stored as it is downloaded and unpacked beside it for the build to read. A type whose zip
GovInfo won't serve falls back to the single files of the bills voted on, packed into a zip of
the same name.
"""

import logging
import urllib.error
import urllib.request
from functools import partial
from pathlib import Path

from bills.billstatus import read_billstatus
from bills.keys import TYPES, BillKey
from votes.files import fetch, fetch_each, pack, unpack

KEY = "govinfo_bills"
BULK = "https://www.govinfo.gov/bulkdata/BILLSTATUS"
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"
TIMEOUT = 300  # seconds: the House bills zip runs to tens of megabytes


def zip_url(congress: int, bill_type: str) -> str:
    return f"{BULK}/{congress}/{bill_type}/BILLSTATUS-{congress}-{bill_type}.zip"


def file_url(key: BillKey) -> str:
    return f"{BULK}/{key.congress}/{key.bill_type}/{file_name(key)}"


def file_name(key: BillKey) -> str:
    return f"BILLSTATUS-{key.congress}{key.bill_type}{key.number}.xml"


def get(url: str) -> bytes | None:
    return fetch(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), TIMEOUT)


def fetch_congress(congress: int, folder: Path, voted: set[BillKey]) -> list[tuple[str, Path]]:
    """Each bill type's zip for the Congress saved into the folder and unpacked; (address, zip) each.

    A type whose zip GovInfo won't serve is made from the single files of its voted bills instead.
    Every file is read once here, so a file the reader can't make sense of stops the fetch by name,
    and the log shows how many bills carry each detail.
    """
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for bill_type in TYPES:
        url = zip_url(congress, bill_type)
        archive = folder / f"{bill_type}.zip"
        try:
            body = get(url)
        except urllib.error.HTTPError as error:
            if error.code < 500:
                raise
            logging.warning(f"{url}: GovInfo answered {error.code}; fetching the voted bills one by one")
            keys = sorted(key for key in voted if key.bill_type == bill_type)
            url = f"{BULK}/{congress}/{bill_type}/ ({len(keys):,} voted bills' files)"
            type_folder = folder / bill_type
            type_folder.mkdir(exist_ok=True)
            fetch_each(keys, partial(save_file, folder=type_folder))
            pack(type_folder)
        else:
            if body is None:
                raise FileNotFoundError(f"{url}: GovInfo has no such file")
            archive.write_bytes(body)
            unpack(archive)
        log_coverage(url, sorted((folder / bill_type).glob("BILLSTATUS-*.xml")))
        saved.append((url, archive))
    return saved


def save_file(key: BillKey, folder: Path) -> Path:
    """The bill's file saved into the folder; a bill GovInfo has no file for yet is logged and left out."""
    path = folder / file_name(key)
    body = get(file_url(key))
    if body is None:
        logging.warning(f"{file_url(key)}: GovInfo has no file for this voted bill yet")
    else:
        path.write_bytes(body)
    return path


def log_coverage(url: str, paths: list[Path]) -> None:
    bills = []
    for path in paths:
        try:
            bills.append(read_billstatus(path.read_bytes()))
        except (ValueError, KeyError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    counts = {
        "summary": sum(bill.summary_text is not None for bill in bills),
        "short title": sum(bill.short_title is not None for bill in bills),
        "policy area": sum(bill.policy_area is not None for bill in bills),
        "sponsor": sum(bill.sponsor_bioguide_id is not None for bill in bills),
        "latest action": sum(bill.latest_action is not None for bill in bills),
    }
    newest = max((bill.update_date for bill in bills), default="none")
    detail = ", ".join(f"{count:,} with {name}" for name, count in counts.items())
    logging.info(f"{url}: {len(bills):,} bills, {detail}; newest update {newest}")


def read_saved(raw_dir: Path) -> list[tuple[bytes, str]]:
    """Every bill file saved, with its address on GovInfo."""
    return [
        (path.read_bytes(), f"{BULK}/{path.parent.parent.name}/{path.parent.name}/{path.name}")
        for path in sorted(raw_dir.glob(f"*/{KEY}/*/*/BILLSTATUS-*.xml"))
    ]
