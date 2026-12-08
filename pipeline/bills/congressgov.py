"""Bill details from Congress.gov's API for every bill a saved roll call was on.

Each bill's responses (the bill, its CRS summaries, its titles), as the API served them, are saved
together in one JSON file, beside the bill's entry in its Congress's bill list. That entry's update dates
decide when the bill is fetched again: a bill whose list entry is unchanged since its file was saved is
not asked for. Each Congress's files are packed into one zip, as a chamber's votes are.

Addresses from Congress.gov's API docs (github.com/LibraryOfCongress/api.congress.gov), read Dec 8, 2026:
https://api.congress.gov/v3/bill/{congress} lists a Congress's bills, 250 a page, and
https://api.congress.gov/v3/bill/{congress}/{type}/{number}, with /summaries and /titles, is each bill.
The key goes in the X-Api-Key header, never in an address. The API allows 5,000 requests an hour, so
requests go one at a time, 0.75 seconds apart.
"""

import json
import logging
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode

from bills.keys import BillKey, of_house_roll_call, of_senate_roll_call
from votes import house, senate
from votes.files import fetch, pack

KEY = "congressgov_bills"
API_KEY_VARIABLE = "CONGRESS_GOV_API_KEY"
API = "https://api.congress.gov/v3"
PAUSE = 0.75  # seconds between requests: 4,800 an hour at most
PAGE = 250
PARTS = ("summaries", "titles")


def congress_url(congress: int) -> str:
    return f"{API}/bill/{congress}"


def bill_url(key: BillKey) -> str:
    return f"{congress_url(key.congress)}/{key.bill_type}/{key.number}"


def bills_voted(raw_dir: Path) -> dict[int, set[BillKey]]:
    """Every bill a saved roll call was on, by Congress."""
    keys = [of_house_roll_call(roll_call) for roll_call, _ in house.read_saved(raw_dir)]
    keys += [of_senate_roll_call(roll_call) for roll_call, _ in senate.read_saved(raw_dir)]
    by_congress: dict[int, set[BillKey]] = defaultdict(set)
    for key in keys:
        if key is not None:
            by_congress[key.congress].add(key)
    return dict(by_congress)


def get(path: str, api_key: str, **params: int | str) -> dict:
    query = urlencode({"format": "json", **params})
    request = urllib.request.Request(f"{API}/{path}?{query}", headers={"X-Api-Key": api_key})
    body = fetch(request)
    time.sleep(PAUSE)
    if body is None:
        raise FileNotFoundError(f"{API}/{path}: Congress.gov has no such record")
    return json.loads(body)


def list_bills(congress: int, api_key: str) -> dict[tuple[str, int], dict]:
    """The Congress's bill list, keyed by (type, number), each entry as listed."""
    listed: dict[tuple[str, int], dict] = {}
    offset = 0
    while True:
        page = get(f"bill/{congress}", api_key, limit=PAGE, offset=offset)
        for entry in page["bills"]:
            listed[(entry["type"].lower(), int(entry["number"]))] = entry
        offset += PAGE
        if offset >= page["pagination"]["count"] or not page["bills"]:
            return listed


def save_bill(key: BillKey, listed: dict | None, path: Path, api_key: str) -> None:
    item = f"bill/{key.congress}/{key.bill_type}/{key.number}"
    saved = {"listed": listed, "bill": get(item, api_key)["bill"]}
    for part in PARTS:
        saved[part] = get(f"{item}/{part}", api_key, limit=PAGE)[part]
    path.write_text(json.dumps(saved, sort_keys=True, ensure_ascii=False) + "\n")


def is_current(path: Path, listed: dict | None) -> bool:
    return listed is not None and path.exists() and json.loads(path.read_text())["listed"] == listed


def fetch_congress(congress: int, keys: set[BillKey], folder: Path, api_key: str) -> Path:
    """The Congress's voted bills saved into the folder and packed; a bill saved there and unchanged since
    is kept as it is."""
    folder.mkdir(parents=True, exist_ok=True)
    listed = list_bills(congress, api_key)
    stale = [
        key
        for key in sorted(keys)
        if not is_current(folder / f"{key.name}.json", listed.get((key.bill_type, key.number)))
    ]
    logging.info(f"Congress {congress}: {len(keys):,} bills voted on, {len(stale):,} to fetch")
    for done, key in enumerate(stale, start=1):
        save_bill(key, listed.get((key.bill_type, key.number)), folder / f"{key.name}.json", api_key)
        if done % 100 == 0:
            logging.info(f"Congress {congress}: {done:,} of {len(stale):,} bills fetched")
    return pack(folder, "*.json")


def read_saved(raw_dir: Path) -> list[tuple[BillKey, dict]]:
    """Every bill saved, with its responses as saved."""
    saved = []
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json")):
        response = json.loads(path.read_text())
        bill = response["bill"]
        saved.append((BillKey(int(bill["congress"]), bill["type"].lower(), int(bill["number"])), response))
    return saved
