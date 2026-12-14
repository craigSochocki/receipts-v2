"""Saved copies of campaign sites on the Internet Archive: the captures it holds of each site.

Promises are read from what candidates said on their own campaign sites, as saved at the time.
Each site comes from rules/seeds/campaign_sites.csv for now, a hand-kept list. FEC filings, where a
campaign lists its web address when it registers, come first once they are fetched, and the list
fills the blanks (Craig, Dec 14, 2026: "Both").

The Internet Archive's capture index (its CDX server, https://web.archive.org/cdx/search/cdx) lists
every saved copy of a site. Kept: HTML pages served whole (status 200), saved during the campaign,
from January 1 of the year before the election through election day, one row per page version.
"""

import csv
import json
import logging
import time
import urllib.error
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

from votes.files import fetch, pack

KEY = "campaign_captures"
SITES = Path(__file__).parents[2] / "rules" / "seeds" / "campaign_sites.csv"
INDEX = "https://web.archive.org/cdx/search/cdx"
FIELDS = ["timestamp", "original", "digest", "statuscode", "mimetype", "length"]
LIMIT = 5000  # captures per site; a campaign site rarely has more page versions in one run
# The index answers a quick run of requests with 503 Service Unavailable (seen Dec 14, 2026),
# so sites are asked for slowly.
PAUSE = 5  # seconds between sites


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
    first_listed = {}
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


def fetch_captures(sites: list[CampaignSite], folder: Path) -> Path | None:
    """Each site's capture list, saved as served and packed into one zip. None when none was saved.

    A site the index still can't answer after its retries is left out of tonight's zip, with a
    warning, so one site never stops the nightly run.
    """
    folder.mkdir(parents=True, exist_ok=True)
    for site in sites:
        try:
            body = fetch(index_url(site)) or b""
        except (urllib.error.URLError, TimeoutError) as error:
            logging.warning(f"{file_name(site)}: capture index unavailable, left out tonight ({error})")
            continue
        read_captures(body)
        (folder / file_name(site)).write_bytes(body)
        time.sleep(PAUSE)
    return pack(folder, "*.json") if any(folder.glob("*.json")) else None


def read_saved(raw_dir: Path) -> list[tuple[CampaignSite, Capture]]:
    return [
        (site_of(path), capture)
        for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json"))
        for capture in read_captures(path.read_bytes())
    ]
