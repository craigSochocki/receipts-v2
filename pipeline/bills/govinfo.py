"""Bill details from GovInfo's bulk Bill Status files, for every bill of the sitting Congress.

GovInfo publishes one zip per Congress per bill type, holding one BILLSTATUS XML file per bill
(https://www.govinfo.gov/bulkdata/xml/BILLSTATUS/{congress}/{type}/BILLSTATUS-{congress}-{type}.zip,
with BILLSTATUS-119hjres7.xml inside). No key is needed, and eight downloads cover a Congress, where
Congress.gov's API takes three calls per bill. The folder listing read Dec 8, 2026 showed files changed
the day before, though GovInfo doesn't publish how often it refreshes them.

Each zip is stored as it is downloaded and unpacked beside it for the build to read.
"""

import logging
import urllib.request
from pathlib import Path

from bills.billstatus import read_billstatus
from bills.keys import TYPES
from votes.files import fetch, unpack

KEY = "govinfo_bills"
BULK = "https://www.govinfo.gov/bulkdata/xml/BILLSTATUS"
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"
TIMEOUT = 300  # seconds: the House bills zip runs to tens of megabytes


def zip_url(congress: int, bill_type: str) -> str:
    return f"{BULK}/{congress}/{bill_type}/BILLSTATUS-{congress}-{bill_type}.zip"


def fetch_congress(congress: int, folder: Path) -> list[tuple[str, Path]]:
    """Each bill type's zip for the Congress saved into the folder and unpacked; (address, zip) each.

    Every file is read once here, so a file the reader can't make sense of stops the fetch by name,
    and the log shows how many bills carry each detail.
    """
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for bill_type in TYPES:
        url = zip_url(congress, bill_type)
        body = fetch(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), TIMEOUT)
        if body is None:
            raise FileNotFoundError(f"{url}: GovInfo has no such file")
        archive = folder / f"{bill_type}.zip"
        archive.write_bytes(body)
        log_coverage(url, sorted(unpack(archive).glob("BILLSTATUS-*.xml")))
        saved.append((url, archive))
    return saved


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
    """Every bill file saved, with the address of the zip it came in."""
    return [
        (path.read_bytes(), zip_url(int(path.parent.parent.name), path.parent.name))
        for path in sorted(raw_dir.glob(f"*/{KEY}/*/*/BILLSTATUS-*.xml"))
    ]
