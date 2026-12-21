"""Our own saved copies of each campaign site's home and issues pages, as the live site serves them.

Craig, Dec 14, 2026: "Live sites now". After the 2026 election, winners' campaign sites still show the
campaign they won, until sites are rewritten for the new term. The Internet Archive (statements.wayback)
answers a few sites a night, so the home page and the issues pages it links to are saved here as
served, each with its SHA-256 and the time saved. A copy saved after election day is not proof of what
the site said before it; the Archive's dated captures stay the record for that.

Sites are the same list as the Archive's: the address each serving member's campaign committee gave
the FEC, with the hand-kept list filling blanks. A site saved once is kept and not asked for again.
Pages a site's robots.txt asks crawlers to skip are skipped.

When a site can't be read (Craig, Dec 15, 2026: "F, B and G"):
- A home page that sends us on to another site is followed only when the new address names the member
  (keatingforcongress.com for billkeating.org); a lapsed domain now selling something else never is.
- A bare address that doesn't answer is tried again with www.
- When neither answers, the Internet Archive's copies nearest the member's last election day are saved
  instead, each with the copy's Archive address as its served address, so a reader can open it there.

Each site's pages sit side by side in one folder, packed into one zip: {candidate}_{site}.NNN.html,
one per page, and {candidate}_{site}.json, which lists every page with the address asked for, the
address served after redirects, its SHA-256 and when it was saved.
"""

import hashlib
import http.client
import json
import logging
import re
import time
import unicodedata
import urllib.error
import urllib.request
import urllib.robotparser
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import cast
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

from statements.fec_websites import SHARED_HOSTS, USER_AGENT
from statements.issue_words import ISSUE_WORDS, SKIPPED_WORDS
from statements.wayback import CampaignSite, election_day
from votes.files import pack

KEY = "campaign_pages"
PAGES_PER_SITE = 25
MAX_BYTES = 5_000_000
TIMEOUT = 30
PAUSE = 1  # seconds between pages on one site
WORKERS = 8  # sites saved at once; each site is still asked one page at a time
# A night stops starting new sites once this many seconds have gone; the rest wait for later nights.
BUDGET = 1200
ARCHIVE = "https://web.archive.org/web"
# Words a campaign puts before the member's first name when it moves: teamronny.com, gomarlin.com.
MOVED_PREFIXES = ("team", "elect", "vote", "meet", "go")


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
    found: dict[str, None] = {}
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


@dataclass(frozen=True)
class MemberName:
    """A member's names in lower-case letters only, as written in a web address: "wassermanschultz"."""

    first: str
    last: str
    nickname: str | None = None


def letters(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(character for character in plain.lower() if character.isalpha())


def member_names(roster: Path) -> dict[str, MemberName]:
    """Each serving member's names under each of their FEC candidate IDs."""
    names = {}
    for member in json.loads(roster.read_text()):
        name = member["name"]
        known = MemberName(letters(name["first"]), letters(name["last"]), letters(name.get("nickname") or "") or None)
        for fec_id in member["id"].get("fec") or []:
            names[fec_id] = known
    return names


def names_member(host: str, member: MemberName | None) -> bool:
    """Whether a site the campaign moved to is the member's own: its address holds their last name, as
    debbiewassermanschultz.com, or is their first name or nickname alone or followed by "for", as
    teamronny.com or eliforarizona.com. Shared hosts (donation pages, social media) and government sites
    are never a campaign's own.
    """
    host = host.removeprefix("www.")
    if member is None or host.endswith(".gov") or any(host == shared or host.endswith(f".{shared}") for shared in SHARED_HOSTS):
        return False
    words = letters(host.rsplit(".", 1)[0])
    if len(member.last) >= 4 and member.last in words:
        return True
    for prefix in MOVED_PREFIXES:
        words = words.removeprefix(prefix)
    return any(given_name_first(words, name) for name in (member.last, member.first, member.nickname))


def given_name_first(words: str, name: str | None) -> bool:
    if not name or len(name) < 3 or not words.startswith(name):
        return False
    rest = words.removeprefix(name)
    return rest == "" or rest.startswith("for")


def archived(url: str, near: date) -> tuple[str, str, bytes] | None:
    """The Internet Archive's copy of the page nearest the day given: the copy's address, the address it
    was saved from, and the page as saved. None when the Archive has no copy we could read.
    """
    answer = get(f"{ARCHIVE}/{near:%Y%m%d}id_/{url}")
    if answer is None:
        return None
    served_url, body = answer
    copy = re.fullmatch(r"https?://web\.archive\.org/web/(\d{14})id_/(.+)", served_url)
    if copy is None:
        logging.warning(f"{url}: not saved (the Archive answered from {served_url})")
        return None
    captured_at, saved_from = copy.groups()
    return f"{ARCHIVE}/{captured_at}/{saved_from}", saved_from, body


def live(url: str) -> tuple[str, str, bytes] | None:
    answer = get(url)
    return None if answer is None else (answer[0], answer[0], answer[1])


def crawl(
    site: CampaignSite,
    member: MemberName | None,
    read: Callable[[str], tuple[str, str, bytes] | None],
    homes: list[str],
    allowed: urllib.robotparser.RobotFileParser,
) -> list[tuple[SavedPage, bytes]]:
    """The first home page that answers, then the issues pages it links to and the issues pages those
    link to, up to PAGES_PER_SITE. read gives each page's saved address, the address its links are read
    against, and the page.
    """
    queue, seen, hosts = homes[:1], set(), [site.site]
    saved: list[tuple[SavedPage, bytes]] = []
    while queue and len(saved) < PAGES_PER_SITE:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if not allowed.can_fetch(USER_AGENT, url):
            logging.warning(f"{url}: not saved (robots.txt asks crawlers to skip it)")
            continue
        answer = read(url)
        time.sleep(PAUSE)
        if answer is None:
            if not saved and url in homes and url != homes[-1]:
                queue.insert(0, homes[homes.index(url) + 1])
            continue
        saved_url, page_url, body = answer
        if not any(same_site(page_url, host) for host in hosts):
            moved_to = (urlsplit(page_url).hostname or "").removeprefix("www.")
            if saved or not names_member(moved_to, member):
                logging.warning(f"{url}: not saved (sent on to another site, {page_url})")
                continue
            logging.info(f"{url}: moved to {moved_to}, whose address names the member; saved from there")
            hosts.append(moved_to)
        page = SavedPage(
            asked_url=url,
            served_url=saved_url,
            file=f"{name(site)}.{len(saved):03}.html",
            sha256=hashlib.sha256(body).hexdigest(),
            saved_at=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        saved.append((page, body))
        links = (link for host in hosts for link in issue_links(body, page_url, host))
        queue.extend(link for link in dict.fromkeys(links) if link not in seen)
    return saved


def save_site(site: CampaignSite, folder: Path, member: MemberName | None = None) -> list[SavedPage]:
    """The site's home and issues pages as the live site serves them, trying the www address when the
    bare one doesn't answer. When neither does, the Internet Archive's copies nearest the member's last
    election day, each saved with the copy's Archive address as its served address. Nothing is written
    when no home page can be read.
    """
    home = f"https://{site.site}/"
    saved = crawl(site, member, live, [home, f"https://www.{site.site}/"], robots(site.site))
    if not saved:
        logging.info(f"{name(site)}: live site not saved; asking the Internet Archive")
        near = election_day(site.campaign_year)
        saved = crawl(site, member, lambda url: archived(url, near), [home], allow_all())
    if not saved:
        logging.warning(f"{name(site)}: home page not saved; asked again next night")
        return []
    folder.mkdir(parents=True, exist_ok=True)
    for page, body in saved:
        (folder / page.file).write_bytes(body)
    pages = [page for page, _ in saved]
    (folder / f"{name(site)}.json").write_text(json.dumps([asdict(page) for page in pages], indent=1))
    return pages


def allow_all() -> urllib.robotparser.RobotFileParser:
    parser = urllib.robotparser.RobotFileParser()
    parser.parse([])
    return parser


def save_sites(
    sites: Iterable[CampaignSite], folder: Path, names: dict[str, MemberName] | None = None, budget: float = BUDGET
) -> Path | None:
    """Each site not saved before, several at once, until budget seconds have gone; the folder
    packed. None when nothing is saved.
    """
    folder.mkdir(parents=True, exist_ok=True)
    missing = [site for site in sites if not (folder / f"{name(site)}.json").exists()]
    deadline = time.monotonic() + budget
    names = names or {}

    def save_in_time(site: CampaignSite) -> bool:
        if time.monotonic() > deadline:
            return False
        save_site(site, folder, names.get(site.candidate_id))
        return True

    with ThreadPoolExecutor(WORKERS) as pool:
        asked = sum(pool.map(save_in_time, missing))
    saved = len(list(folder.glob("*.json")))
    logging.info(f"{KEY}: {asked:,} sites asked for, {len(missing) - asked:,} left for later nights, {saved:,} saved in all")
    return pack(folder, "*") if saved else None


def read_saved(raw_dir: Path) -> list[tuple[str, str, SavedPage]]:
    """Each saved page with the candidate and site it was saved for."""
    # name() writes candidate_site. A site can itself contain underscores.
    return [
        (*cast(tuple[str, str], tuple(index.stem.split("_", 1))), SavedPage(**page))
        for index in sorted(raw_dir.glob(f"*/{KEY}/*/*.json"))
        for page in json.loads(index.read_text())
    ]
