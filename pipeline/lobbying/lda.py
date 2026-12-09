"""Lobbying disclosure filings (LD-2) from the Lobbying Disclosure Act database's API, lda.gov.

Addresses and fields from the API itself, read Dec 9, 2026 (a CI run that printed its answers):
https://lda.gov/api/v1/filings/ lists filings 25 a page (page_size is capped there, whatever is asked), each with
its UUID, type, year and period, income and expenses, registrant, client and a list of lobbying activities
(general issue code and a free-text description). The list takes filing_year, filing_period and
filing_dt_posted_after. A key goes in the header "Authorization: Token <key>"; a wrong key is a 401, and no
key is anonymous at a lower rate. With a key the API allows 120 requests a minute, so requests go one at a time,
0.55 seconds apart.

A filing year's quarter is saved as its pages, as served, and packed into one zip, as a chamber's votes are. A quarter
restored from last night is brought up to date by asking only for filings posted since its newest one, saved as
"since" pages beside the first ones, from the day before that filing: late filings and amendments arrive that way.
Reading drops a filing a later page serves again.

Start year: filings from 2025 on, the sitting Congress (Craig, Dec 9, 2026: start with the most recent, backfill
after the scaffolding is built). SINCE_YEAR is the one place to lower.
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlencode

from votes.files import fetch, pack

KEY = "lda_filings"
API_KEY_VARIABLE = "LDA_API_KEY"
API = "https://lda.gov/api/v1"
PAUSE = 0.55  # seconds between requests: under 110 a minute
PAGE = 25
TIMEOUT = 120
SINCE_YEAR = 2025
PERIODS = ("first_quarter", "second_quarter", "third_quarter", "fourth_quarter")
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"
SAMPLE_MARK = "sample.json"  # an empty page that tells the next run this quarter is partial
SAMPLE_VARIABLE = "LDA_SAMPLE_PAGES"  # set on PR dry runs and sample runs: how many pages of each quarter to fetch


def quarters(today: date) -> list[tuple[int, str]]:
    """Every (year, period) from SINCE_YEAR through the quarter today is in."""
    this_quarter = (today.month - 1) // 3
    return [
        (year, PERIODS[quarter])
        for year in range(SINCE_YEAR, today.year + 1)
        for quarter in range(4)
        if year < today.year or quarter <= this_quarter
    ]


def quarter_url(year: int, period: str) -> str:
    return f"{API}/filings/?{urlencode({'filing_year': year, 'filing_period': period})}"


def get(params: dict[str, int | str], api_key: str) -> dict:
    url = f"{API}/filings/?{urlencode({**params, 'page_size': PAGE})}"
    headers = {"Authorization": f"Token {api_key}", "User-Agent": USER_AGENT, "Accept": "application/json"}
    try:
        body = fetch(urllib.request.Request(url, headers=headers), TIMEOUT)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{url}: lda.gov refused it ({error.code})") from error
    time.sleep(PAUSE)
    if body is None:
        raise FileNotFoundError(f"{url}: lda.gov has no such page")
    return json.loads(body)


def save_pages(params: dict[str, int | str], folder: Path, stem: str, api_key: str, limit: int | None) -> int:
    """Every page of the query saved as <stem>-0001.json and on; how many filings it held."""
    page, filings = 1, 0
    while True:
        response = get({**params, "page": page}, api_key)
        (folder / f"{stem}-{page:04d}.json").write_text(json.dumps(response, sort_keys=True, ensure_ascii=False) + "\n")
        filings += len(response["results"])
        if page == 1:
            logging.info(f"{folder.name}: {response['count']:,} filings matched {stem}")
        if not response["next"] or (limit is not None and page >= limit):
            return filings
        page += 1


def forget_sample(folder: Path) -> None:
    """A quarter restored from a sample run holds only part of it, so the next run fetches the whole quarter."""
    if (folder / SAMPLE_MARK).exists():
        for path in folder.glob("*.json"):
            path.unlink()


def newest_posted(folder: Path) -> str | None:
    """The date (YYYY-MM-DD) of the newest posting in the folder's pages."""
    posted = [
        filing["dt_posted"][:10]
        for path in folder.glob("*.json")
        for filing in json.loads(path.read_text())["results"]
    ]
    return max(posted, default=None)


def fetch_quarter(year: int, period: str, folder: Path, api_key: str, limit: int | None = None) -> Path:
    """The quarter's pages in the folder, packed. A folder restored from last night gets only what was posted since."""
    folder.mkdir(parents=True, exist_ok=True)
    forget_sample(folder)
    newest = newest_posted(folder)
    if newest is None:
        save_pages({"filing_year": year, "filing_period": period}, folder, "page", api_key, limit)
    else:
        # From the day before the newest posting, so a filing posted later that same day is not missed.
        since = (date.fromisoformat(newest) - timedelta(days=1)).isoformat()
        params = {"filing_year": year, "filing_period": period, "filing_dt_posted_after": since}
        added = save_pages(params, folder, f"since-{since}", api_key, limit)
        logging.info(f"{folder.name}: {added:,} filings posted since {since}")
    if limit is not None:
        (folder / SAMPLE_MARK).write_text(json.dumps({"results": [], "sample_pages": limit}) + "\n")
    return pack(folder, "*.json")


def read_saved(raw_dir: Path) -> list[dict]:
    """Every filing saved, once each: where pages repeat a filing, the one in the last page read stands."""
    by_uuid: dict[str, dict] = {}
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json")):
        for filing in json.loads(path.read_text())["results"]:
            by_uuid[filing["filing_uuid"]] = filing
    return list(by_uuid.values())


def api_key() -> str:
    key = os.environ.get(API_KEY_VARIABLE)
    if not key:
        raise SystemExit(f"{KEY} needs {API_KEY_VARIABLE} set")
    return key
