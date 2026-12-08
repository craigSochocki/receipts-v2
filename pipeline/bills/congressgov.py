"""Bill details from Congress.gov's API for every bill a saved roll call was on.

Each bill's responses (the bill, its CRS summaries, its titles), as the API served them, are saved
together in one JSON file, beside the bill's entry in its Congress's bill list. That entry's update dates
decide when the bill is fetched again: a bill whose list entry is unchanged since its file was saved, and
whose amendment votes are the ones it was saved for, is not asked for. Each Congress's files are packed
into one zip, as a chamber's votes are.

A bill with an amendment vote also saves its amendment list and each voted amendment's record. The Senate's
vote file names the S.Amdt. number. The House Clerk's names only the amendment's place in the bill's floor
consideration ("33"), which Congress.gov's action text writes as "(A033)": the House amendment is the one
in the bill's amendment list whose latest action names that place first, or, failing that, whose own
actions say "Amendment (A033) offered". A vote whose amendment isn't found is saved with no record, and a
warning check lists it.

Addresses from Congress.gov's API docs (github.com/LibraryOfCongress/api.congress.gov), read Dec 8, 2026:
https://api.congress.gov/v3/bill/{congress} lists a Congress's bills, 250 a page, and
https://api.congress.gov/v3/bill/{congress}/{type}/{number}, with /summaries, /titles and /amendments, is
each bill, and https://api.congress.gov/v3/amendment/{congress}/{hamdt|samdt}/{number}, with /actions, each
amendment.
The key goes in the X-Api-Key header, never in an address. The API allows 5,000 requests an hour, so
requests go one at a time, 0.75 seconds apart.
"""

import json
import logging
import re
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlencode

from bills.keys import (
    AmendmentVote,
    BillKey,
    amendment_of_house_roll_call,
    amendment_of_senate_roll_call,
    of_house_roll_call,
    of_senate_roll_call,
)
from votes import house, senate
from votes.files import fetch, pack

KEY = "congressgov_bills"
API_KEY_VARIABLE = "CONGRESS_GOV_API_KEY"
API = "https://api.congress.gov/v3"
PAUSE = 0.75  # seconds between requests: 4,800 an hour at most
PAGE = 250
PARTS = ("summaries", "titles")
FIRST_PLACE = re.compile(r"\(A(\d+)\)")
OFFERED = re.compile(r"Amendment \(A(\d+)\) offered")


def congress_url(congress: int) -> str:
    return f"{API}/bill/{congress}"


def bill_url(key: BillKey) -> str:
    return f"{congress_url(key.congress)}/{key.bill_type}/{key.number}"


def bills_voted(raw_dir: Path) -> dict[int, dict[BillKey, set[AmendmentVote]]]:
    """Every bill a saved roll call was on, by Congress, with the amendments to it that were voted on."""
    pairs = [
        (of_house_roll_call(roll_call), amendment_of_house_roll_call(roll_call))
        for roll_call, _ in house.read_saved(raw_dir)
    ]
    pairs += [
        (of_senate_roll_call(roll_call), amendment_of_senate_roll_call(roll_call))
        for roll_call, _ in senate.read_saved(raw_dir)
    ]
    by_congress: dict[int, dict[BillKey, set[AmendmentVote]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for key, amendment in pairs:
        if key is not None:
            votes = by_congress[key.congress][key]
            if amendment is not None:
                votes.add(amendment)
    return {congress: dict(bills) for congress, bills in by_congress.items()}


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


def get_all(path: str, field: str, api_key: str) -> list[dict]:
    """Every item of a paged list."""
    items: list[dict] = []
    while True:
        page = get(path, api_key, limit=PAGE, offset=len(items))
        items += page[field]
        if len(items) >= page.get("pagination", {}).get("count", 0) or not page[field]:
            return items


def save_bill(
    key: BillKey, listed: dict | None, votes: set[AmendmentVote], path: Path, api_key: str
) -> None:
    item = f"bill/{key.congress}/{key.bill_type}/{key.number}"
    saved = {
        "listed": listed,
        "bill": get(item, api_key)["bill"],
        "amendment_votes": vote_list(votes),
    }
    for part in PARTS:
        saved[part] = get(f"{item}/{part}", api_key, limit=PAGE)[part]
    if votes:
        amendments = get_all(f"{item}/amendments", "amendments", api_key)
        saved["amendments"] = amendments
        saved["voted_amendments"] = voted_amendments(key.congress, votes, amendments, api_key)
    path.write_text(json.dumps(saved, sort_keys=True, ensure_ascii=False) + "\n")


def vote_list(votes: set[AmendmentVote]) -> list[list]:
    return [[vote.chamber, vote.number] for vote in sorted(votes)]


def voted_amendments(
    congress: int, votes: set[AmendmentVote], amendments: list[dict], api_key: str
) -> list[dict]:
    """Each voted amendment's record, found as the module docstring says; None where it isn't found."""
    found: dict[AmendmentVote, tuple[str, int]] = {
        vote: ("samdt", vote.number) for vote in votes if vote.chamber == "S"
    }
    house_amendments = [
        entry for entry in amendments if (entry.get("type") or "").upper() == "HAMDT"
    ]
    places = {vote.number for vote in votes if vote.chamber == "H"}

    def place_found(place: int, entry: dict) -> None:
        if place in places:
            found.setdefault(AmendmentVote("H", place), ("hamdt", int(entry["number"])))

    for entry in house_amendments:
        first = FIRST_PLACE.search((entry.get("latestAction") or {}).get("text") or "")
        if first:
            place_found(int(first.group(1)), entry)
    matched = {number for kind, number in found.values() if kind == "hamdt"}
    for entry in house_amendments:
        if all(AmendmentVote("H", place) in found for place in places):
            break
        if int(entry["number"]) in matched:
            continue
        for action in get_all(
            f"amendment/{congress}/hamdt/{entry['number']}/actions", "actions", api_key
        ):
            offered = OFFERED.search(action.get("text") or "")
            if offered:
                place_found(int(offered.group(1)), entry)
                break
    saved = []
    for vote in sorted(votes):
        record = None
        if vote in found:
            kind, number = found[vote]
            try:
                record = get(f"amendment/{congress}/{kind}/{number}", api_key)["amendment"]
            except FileNotFoundError:
                logging.warning(f"Congress {congress}: {kind} {number} has no Congress.gov record")
        saved.append({"vote": [vote.chamber, vote.number], "amendment": record})
    return saved


def is_current(path: Path, listed: dict | None, votes: set[AmendmentVote]) -> bool:
    if listed is None or not path.exists():
        return False
    saved = json.loads(path.read_text())
    return saved["listed"] == listed and saved.get("amendment_votes", []) == vote_list(votes)


def fetch_congress(
    congress: int, bills: dict[BillKey, set[AmendmentVote]], folder: Path, api_key: str
) -> Path:
    """The Congress's voted bills, with their voted amendments, saved into the folder and packed; a bill saved
    there and unchanged since is kept as it is."""
    folder.mkdir(parents=True, exist_ok=True)
    listed = list_bills(congress, api_key)
    stale = [
        key
        for key in sorted(bills)
        if not is_current(
            folder / f"{key.name}.json", listed.get((key.bill_type, key.number)), bills[key]
        )
    ]
    logging.info(f"Congress {congress}: {len(bills):,} bills voted on, {len(stale):,} to fetch")
    for done, key in enumerate(stale, start=1):
        listing = listed.get((key.bill_type, key.number))
        save_bill(key, listing, bills[key], folder / f"{key.name}.json", api_key)
        if done % 100 == 0:
            logging.info(f"Congress {congress}: {done:,} of {len(stale):,} bills fetched")
    return pack(folder, "*.json")


def read_saved(raw_dir: Path) -> list[tuple[BillKey, dict]]:
    """Every bill saved, with its responses as saved."""
    saved = []
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json")):
        response = json.loads(path.read_text())
        bill = response["bill"]
        saved.append(
            (BillKey(int(bill["congress"]), bill["type"].lower(), int(bill["number"])), response)
        )
    return saved
