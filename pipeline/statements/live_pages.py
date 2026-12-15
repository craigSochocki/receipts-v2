"""Our own saved copies of each campaign site's home and issues pages, as the live site serves them.

Craig, Dec 14, 2026: "Live sites now". After the 2026 election, winners' campaign sites still show the
campaign they won, until sites are rewritten for the new term. The Internet Archive (statements.wayback)
answers a few sites a night, so the home page and the issues pages it links to are saved here as
served, each with its SHA-256 and the time saved. A copy saved after election day is not proof of what
the site said before it; the Archive's dated captures stay the record for that.

Sites are the same list as the Archive's: the address each serving member's campaign committee gave
the FEC, with the hand-kept list filling blanks. A site saved once is kept and not asked for again.
Pages a site's robots.txt asks crawlers to skip are skipped.

Each site's pages sit side by side in one folder, packed into one zip: {candidate}_{site}.NNN.html,
one per page, and {candidate}_{site}.json, which lists every page with the address asked for, the
address served after redirects, its SHA-256 and when it was saved.
"""

import hashlib
import http.client
import json
import logging
import time
import urllib.error
import urllib.request
import urllib.robotparser
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

from statements.fec_websites import USER_AGENT
from statements.wayback import CampaignSite
from votes.files import pack

KEY = "campaign_pages"
# Words in an address that mark a page about where the candidate stands.
ISSUE_WORDS = (
    "issue", "priorit", "platform", "agenda", "position", "plan", "policy", "policies",
    "where-i-stand", "stand", "values", "vision", "accomplishment", "record", "fighting-for",
)
# Every site has a privacy policy; it says nothing about where the candidate stands.
SKIPPED_WORDS = ("privacy", "terms")
PAGES_PER_SITE = 25
MAX_BYTES = 5_000_000
TIMEOUT = 30
PAUSE = 1  # seconds between pages on one site
WORKERS = 8  # sites saved at once; each site is still asked one page at a time
# A night stops starting new sites once this many seconds have gone; the rest wait for later nights.
BUDGET = 1200


@dataclass(frozen=True)
class SavedPage:
    asked_url: str
    served_url: str  # after redirects
    file: str
    sha256: str
    saved_at: str  # UTC, ISO 8601


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.hrefs.extend(value for name, value in attrs if name == "href" and value)


def same_site(url: str, site: str) -> bool:
    host = (urlsplit(url).hostname or "").removeprefix("www.")
    return host == site or host.endswith(f".{site}")


def cleaned(url: str) -> str:
    """The address without its fragment, with spaces and other unsafe characters in its path escaped."""
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, quote(parts.path or "/", safe="/%:@!$&'()*+,;=-._~"), parts.query, ""))


def issue_links(html: bytes, page_url: str, site: str) -> list[str]:
    """Links on the page to the same site whose address names an issue, in page order, once each."""
    parser = Links()
    parser.feed(html.decode("utf-8", errors="replace"))
    found = {}
    for href in parser.hrefs:
        url = cleaned(urljoin(page_url, href.strip()))
        path = urlsplit(url).path.lower()
        named = any(word in path for word in ISSUE_WORDS) and not any(word in path for word in SKIPPED_WORDS)
        if urlsplit(url).scheme in ("http", "https") and same_site(url, site) and named:
            found.setdefault(url, None)
    return list(found)


def get(url: str) -> tuple[str, bytes] | None:
    """The address served and the page, or None when it isn't an HTML page we could read."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            content_type = response.headers.get("Content-Type", "")
            if "html" not in content_type:
                logging.warning(f"{url}: not saved (not an HTML page: {content_type or 'no content type'})")
                return None
            return response.geturl(), response.read(MAX_BYTES)
    # A bad address on the page raises InvalidURL, an HTTPException; one page never stops the night.
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as error:
        logging.warning(f"{url}: not saved ({error})")
        return None


def robots(site: str) -> urllib.robotparser.RobotFileParser:
    parser = urllib.robotparser.RobotFileParser()
    fetched = get_text(f"https://{site}/robots.txt")
    parser.parse(fetched.splitlines() if fetched is not None else [])
    return parser


def get_text(url: str) -> str | None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read(MAX_BYTES).decode("utf-8", errors="replace")
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        return None


def name(site: CampaignSite) -> str:
    return f"{site.candidate_id}_{site.site}"


def save_site(site: CampaignSite, folder: Path) -> list[SavedPage]:
    """The home page, the issues pages it links to, and the issues pages those link to, up to
    PAGES_PER_SITE, saved as served. Nothing is written when the home page can't be read.
    """
    allowed = robots(site.site)
    queue, seen = [f"https://{site.site}/"], set()
    saved: list[tuple[SavedPage, bytes]] = []
    while queue and len(saved) < PAGES_PER_SITE:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not allowed.can_fetch(USER_AGENT, url):
            logging.warning(f"{url}: not saved (robots.txt asks crawlers to skip it)")
            continue
        answer = get(url)
        time.sleep(PAUSE)
        if answer is None:
            continue
        served_url, body = answer
        if not same_site(served_url, site.site):
            logging.warning(f"{url}: not saved (sent on to another site, {served_url})")
            continue
        page = SavedPage(
            asked_url=url,
            served_url=served_url,
            file=f"{name(site)}.{len(saved):03}.html",
            sha256=hashlib.sha256(body).hexdigest(),
            saved_at=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        saved.append((page, body))
        queue.extend(link for link in issue_links(body, served_url, site.site) if link not in seen)
    if not saved:
        logging.warning(f"{name(site)}: home page not saved; asked again next night")
        return []
    folder.mkdir(parents=True, exist_ok=True)
    for page, body in saved:
        (folder / page.file).write_bytes(body)
    pages = [page for page, _ in saved]
    (folder / f"{name(site)}.json").write_text(json.dumps([asdict(page) for page in pages], indent=1))
    return pages


def save_sites(sites: Iterable[CampaignSite], folder: Path, budget: float = BUDGET) -> Path | None:
    """Each site not saved before, several at once, until budget seconds have gone; the folder
    packed. None when nothing is saved.
    """
    folder.mkdir(parents=True, exist_ok=True)
    missing = [site for site in sites if not (folder / f"{name(site)}.json").exists()]
    deadline = time.monotonic() + budget

    def save_in_time(site: CampaignSite) -> bool:
        if time.monotonic() > deadline:
            return False
        save_site(site, folder)
        return True

    with ThreadPoolExecutor(WORKERS) as pool:
        asked = sum(pool.map(save_in_time, missing))
    saved = len(list(folder.glob("*.json")))
    logging.info(f"{KEY}: {asked:,} sites asked for, {len(missing) - asked:,} left for later nights, {saved:,} saved in all")
    return pack(folder, "*") if saved else None


def read_saved(raw_dir: Path) -> list[tuple[str, str, SavedPage]]:
    """Each saved page with the candidate and site it was saved for."""
    return [
        (*index.stem.split("_", 1), SavedPage(**page))
        for index in sorted(raw_dir.glob(f"*/{KEY}/*/*.json"))
        for page in json.loads(index.read_text())
    ]
