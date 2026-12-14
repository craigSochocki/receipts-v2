"""Campaign web addresses from FEC filings: the website each member's campaign committee gives the FEC.

A campaign lists its web address on its Statement of Organization (Form 1). FEC's API serves it as the
committee's `website`, only in its one-committee record, https://api.open.fec.gov/v1/committee/{id}/
(the committee list leaves it out: openFEC's models/committees.py, read Dec 14, 2026). So each
committee is one request. These addresses come first; rules/seeds/campaign_sites.csv fills the
blanks (Craig, Dec 14, 2026: "Both").

The committees asked for are the principal campaign committees, as the current cycle's candidate
master (cn.txt) names them, of every member now serving (congress-legislators).

The API takes an api.data.gov key, read from FEC_API_KEY or else CONGRESS_GOV_API_KEY (also an
api.data.gov key), sent in the X-Api-Key header, never in an address. A key allows 1,000 requests an
hour, so each night asks for at most PER_NIGHT committees not saved before, slowly, and keeps last
night's files: a full roster fills in over a few nights. A refused request stops the night's asking
and keeps what is saved, so a website lookup never fails the run.
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from votes.files import fetch, pack

KEY = "campaign_websites"
API = "https://api.open.fec.gov/v1"
KEY_VARIABLES = ("FEC_API_KEY", "CONGRESS_GOV_API_KEY")
PER_NIGHT = 150
PAUSE = 2  # seconds between requests
USER_AGENT = "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)"
# A page on one of these is a profile, not the campaign's own site; its whole host can't be asked for.
SHARED_HOSTS = (
    "facebook.com", "twitter.com", "x.com", "instagram.com", "youtube.com", "linkedin.com",
    "tiktok.com", "actblue.com", "winred.com", "secure.actblue.com", "secure.winred.com",
)
CN_COLUMNS = 15
CAND_ID, CAND_PCC = 0, 9


@dataclass(frozen=True)
class CampaignCommittee:
    candidate_id: str
    committee_id: str

    @property
    def file_name(self) -> str:
        return f"{self.candidate_id}_{self.committee_id}.json"


@dataclass(frozen=True)
class CampaignWebsite:
    candidate_id: str
    committee_id: str
    committee_name: str | None
    website: str | None  # as filed; None when the committee left it blank


def host(website: str | None) -> str | None:
    """The site's host without www, as hakeemjeffries.com; None when blank, not a host, or a shared host."""
    if not website:
        return None
    address = website.strip().lower()
    name = (urlsplit(address if "://" in address else f"//{address}").hostname or "").removeprefix("www.")
    if "." not in name or any(name == shared or name.endswith(f".{shared}") for shared in SHARED_HOSTS):
        return None
    return name


def api_key() -> str | None:
    return next((os.environ[name] for name in KEY_VARIABLES if os.environ.get(name)), None)


def committee_url(committee_id: str) -> str:
    return f"{API}/committee/{committee_id}/"


def serving_candidate_ids(roster: Path) -> set[str]:
    members = json.loads(roster.read_text())
    return {fec_id for member in members for fec_id in member["id"].get("fec") or []}


def principal_committees(candidates: Path, serving: set[str]) -> list[CampaignCommittee]:
    """Each serving member's candidate ID with its principal campaign committee, from cn.txt."""
    committees = set()
    for line in candidates.read_text(encoding="latin-1").splitlines():
        fields = line.split("|")
        if len(fields) != CN_COLUMNS:
            raise ValueError(f"{candidates}: expected {CN_COLUMNS} fields, got {len(fields)}")
        if fields[CAND_ID] in serving and fields[CAND_PCC]:
            committees.add(CampaignCommittee(fields[CAND_ID], fields[CAND_PCC]))
    return sorted(committees, key=lambda c: (c.candidate_id, c.committee_id))


def request(committee_id: str, key: str) -> urllib.request.Request:
    headers = {"X-Api-Key": key, "User-Agent": USER_AGENT, "Accept": "application/json"}
    return urllib.request.Request(committee_url(committee_id), headers=headers)


def fetch_websites(
    committees: Iterable[CampaignCommittee], folder: Path, key: str, per_night: int = PER_NIGHT
) -> Path:
    """Saves each committee's record not saved before, up to per_night; returns the folder packed."""
    folder.mkdir(parents=True, exist_ok=True)
    missing = [c for c in committees if not (folder / c.file_name).exists()]
    for committee in missing[:per_night]:
        try:
            body = fetch(request(committee.committee_id, key))
        except urllib.error.HTTPError as error:
            logging.warning(f"{committee_url(committee.committee_id)}: FEC refused it ({error.code}), stopping for tonight")
            break
        if body is not None:
            (folder / committee.file_name).write_bytes(body)
        time.sleep(PAUSE)
    left = max(len(missing) - per_night, 0)
    logging.info(f"{KEY}: {len(missing) - left:,} asked for, {left:,} left for later nights")
    return pack(folder, "*.json")


def read_website(path: Path) -> CampaignWebsite:
    candidate_id, committee_id = path.stem.split("_", 1)
    results = json.loads(path.read_text())["results"]
    record = results[0] if results else {}
    website = (record.get("website") or "").strip() or None
    return CampaignWebsite(candidate_id, committee_id, record.get("name"), website)


def read_saved(raw_dir: Path) -> list[CampaignWebsite]:
    return [read_website(path) for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.json"))]
