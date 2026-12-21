"""Saved copies of campaign sites on the Internet Archive: the captures it holds of each site.

Promises are read from what candidates said on their own campaign sites, as saved at the time.
Each serving member's site comes from the web address their campaign committee gave the FEC
(statements.fec_websites), and rules/seeds/campaign_sites.csv, a hand-kept list, fills the blanks
(Craig, Dec 14, 2026: "Both"). The campaign is the member's last election: the year before their
current term began, or the year it began for a term won in a special election.

A past campaign's captures rarely change, so last night's lists are kept and each night asks for at
most PER_NIGHT sites not saved before.

The Internet Archive's capture index (its CDX server, https://web.archive.org/cdx/search/cdx) lists
every saved copy of a site. Kept: HTML pages served whole (status 200), saved during the campaign,
from January 1 of the year before the election through election day, one row per page version.
Only home and issues pages are asked for, two sites at a time (Craig, Dec 15, 2026: "F, B and G").
"""

import csv
import http.client
import json
import logging
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from statements import fec_websites
from statements.issue_words import ISSUE_WORDS, SKIPPED_WORDS
from votes.files import fetch, pack

KEY = "campaign_captures"
SITES = Path(__file__).parents[2] / "rules" / "seeds" / "campaign_sites.csv"
INDEX = "https://web.archive.org/cdx/search/cdx"
FIELDS = ["timestamp", "original", "digest", "statuscode", "mimetype", "length"]
LIMIT = 5000  # captures per site; a campaign site rarely has more page versions in one run
# The index answers a quick run of requests with 503 Service Unavailable (seen Dec 14, 2026),
# so sites are asked for slowly.
PAUSE = 5  # seconds between sites
PER_NIGHT = 60
# The index can take minutes to list a busy site (PR 207's dry run, Dec 14, 2026), so a night stops
# asking once this many seconds have gone; the rest wait for later nights.
BUDGET = 600
# Two sites at once: twice the sites a night, without the quick run of requests that drew 503s
# (Craig, Dec 15, 2026: "F, B and G").
WORKERS = 2
# Only the pages promises are read from: the home page and pages whose address names an issue, the same
# words statements.live_pages follows. A shorter list is a shorter wait for each site's answer.
HOME_OR_ISSUE = rf"(?i)^https?://[^/]+/?(\?.*)?$|.*({'|'.join(ISSUE_WORDS)}).*"
SKIPPED = rf"(?i).*({'|'.join(SKIPPED_WORDS)}).*"
CHAMBERS = {"rep": "H", "sen": "S"}


@dataclass(frozen=True)
class CampaignSite:
    candidate_id: str
    campaign_year: int  # the election the campaign ran in
    site: str  # the host, as hakeemjeffries.com


@dataclass(frozen=True)
class Capture:
    captured_at: datetime
    page_url: str
    digest: str  # the Archive's checksum of the page as saved
    length: int | None

    @property
    def archive_url(self) -> str:
        return f"https://web.archive.org/web/{self.captured_at:%Y%m%d%H%M%S}/{self.page_url}"


def read_sites(path: Path = SITES) -> list[CampaignSite]:
    with path.open(newline="") as file:
        return [
            CampaignSite(row["candidate_id"], int(row["campaign_year"]), row["site"])
            for row in csv.DictReader(file)
        ]


def last_campaigns(roster: Path) -> dict[str, int]:
    """Each serving member's FEC ID for the chamber they sit in, with the year of their last election."""
    campaigns = {}
    for member in json.loads(roster.read_text()):
        term = member["terms"][-1]
        start = date.fromisoformat(term["start"])
        year = start.year - 1 if start.month == 1 else start.year
        for fec_id in member["id"].get("fec") or []:
            if fec_id.startswith(CHAMBERS[term["type"]]):
                campaigns[fec_id] = year
    return campaigns


def campaign_sites(raw_dir: Path, roster: Path, hand_kept: list[CampaignSite]) -> list[CampaignSite]:
    """Each serving member's last campaign site: the FEC's first, the hand-kept list for the rest."""
    years = last_campaigns(roster)
    sites = {
        website.candidate_id: CampaignSite(website.candidate_id, years[website.candidate_id], name)
        for website in fec_websites.read_saved(raw_dir)
        if website.candidate_id in years and (name := fec_websites.host(website.website))
    }
    for site in hand_kept:
        sites.setdefault(site.candidate_id, site)
    return sorted(sites.values(), key=lambda site: (site.candidate_id, site.campaign_year))


def election_day(year: int) -> date:
    """The Tuesday after the first Monday in November."""
    first = date(year, 11, 1)
    first_monday = first + timedelta(days=-first.weekday() % 7)
    return first_monday + timedelta(days=1)


def campaign_window(year: int) -> tuple[date, date]:
    return date(year - 1, 1, 1), election_day(year)


def index_url(site: CampaignSite) -> str:
    start, end = campaign_window(site.campaign_year)
    query = [
        ("url", site.site),
        ("matchType", "domain"),  # the host and every subdomain, www included
        ("from", f"{start:%Y%m%d}"),
        ("to", f"{end:%Y%m%d}"),
        ("output", "json"),
        ("fl", ",".join(FIELDS)),
        ("filter", "statuscode:200"),
        ("filter", "mimetype:text/html"),
        ("filter", f"original:{HOME_OR_ISSUE}"),
        ("filter", f"!original:{SKIPPED}"),
        ("collapse", "digest"),
        ("limit", str(LIMIT)),
    ]
    return f"{INDEX}?{urlencode(query)}"


def file_name(site: CampaignSite) -> str:
    return f"{site.candidate_id}_{site.campaign_year}_{site.site}.json"


def site_of(path: Path) -> CampaignSite:
    candidate_id, year, site = path.stem.split("_", 2)
    return CampaignSite(candidate_id, int(year), site)


def read_captures(body: bytes) -> list[Capture]:
    """The index's answer: a header row of field names, then one row per capture. Empty when none."""
    rows = json.loads(body) if body.strip() else []
    if not rows:
        return []
    header, *captures = rows
    if header != FIELDS:
        raise ValueError(f"capture index fields changed: {header}")
    # The index can list one capture (same time, same page) more than once; its archive address is one copy.
    first_listed: dict[tuple[str, str], tuple[str, str]] = {}
    for timestamp, page_url, digest, _status, _mimetype, length in captures:
        first_listed.setdefault((timestamp, page_url), (digest, length))
    return [
        Capture(
            captured_at=datetime.strptime(timestamp, "%Y%m%d%H%M%S"),
            page_url=page_url,
            digest=digest,
            length=int(length) if length.isdigit() else None,
        )
        for (timestamp, page_url), (digest, length) in first_listed.items()
    ]


def fetch_captures(
    sites: list[CampaignSite], folder: Path, per_night: int = PER_NIGHT, budget: float = BUDGET
) -> Path | None:
    """Each site's capture list not saved before, up to per_night and within budget seconds, saved as
    served; the folder packed. None when nothing is saved.

    A site the index still can't answer after its retries is left out of tonight's zip, with a
    warning, so one site never stops the nightly run.
    """
    folder.mkdir(parents=True, exist_ok=True)
    missing = [site for site in sites if not (folder / file_name(site)).exists()]
    deadline = time.monotonic() + budget

    def save_in_time(site: CampaignSite) -> bool:
        if time.monotonic() > deadline:
            return False
        try:
            body = fetch(index_url(site)) or b""
        # The index can also break off a long answer partway (IncompleteRead, PR 207's dry run).
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException) as error:
            logging.warning(f"{file_name(site)}: capture index unavailable, left out tonight ({error})")
            return True
        read_captures(body)
        (folder / file_name(site)).write_bytes(body)
        time.sleep(PAUSE)
        return True

    with ThreadPoolExecutor(WORKERS) as pool:
        asked = sum(pool.map(save_in_time, missing[:per_night]))
    logging.info(f"{KEY}: {asked:,} sites asked for, {len(missing) - asked:,} left for later nights")
    return pack(folder, "*.json") if any(folder.glob("*.json")) else None


def read_saved(raw_dir: Path) -> list[tuple[CampaignSite, Capture]]:
    return [
        (site_of(path), capture)
        for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json"))
        for capture in read_captures(path.read_bytes())
    ]
