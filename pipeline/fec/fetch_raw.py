"""Fetch raw FEC files for one cycle into a folder, with a checksum manifest.

Run from the repo root:

    python3 -m fec.fetch_raw 2026 cn cm ccl webl committee_summary pas2 oth indiv ie callthemap legislators house_votes senate_votes house_schedule campaign_websites campaign_pages campaign_captures govinfo_bills govinfo_bill_texts ces voteview

house_votes fetches every House roll call of the Congress now sitting, one XML file each,
and packs each calendar year's into one zip; senate_votes does the same for each Senate session.
house_schedule fetches each week's House floor schedule file of the Congress now sitting, through
next week, packed into one zip.
campaign_websites fetches the web address each serving member's campaign committee gave the FEC
(statements.fec_websites), so it comes after cn and legislators; it reads FEC_API_KEY or
CONGRESS_GOV_API_KEY, and keeps last night's files.
campaign_pages saves our own copy of each serving member's campaign home page and the issues pages it
links to (statements.live_pages), so it comes after campaign_websites; it keeps last night's copies.
campaign_captures fetches the Internet Archive's list of saved copies of each serving member's last
campaign site during that campaign (statements.wayback), so it comes after campaign_websites; it keeps
last night's lists.
congressgov_bills fetches Congress.gov's record of every bill a saved roll call of the sitting Congress
was on (bills.congressgov), so it comes after both; it reads CONGRESS_GOV_API_KEY.
lda_filings fetches lobbying filings from lda.gov, one zip per quarter (lobbying.lda).
govinfo_bills fetches GovInfo's Bill Status zips of the sitting Congress, one per bill type (bills.govinfo).
govinfo_bill_texts fetches GovInfo's BILLS zips of the sitting Congress, one per session and bill type
(bills.govinfo_texts): the bills' own words, where Bill Status carries the summaries.
callthemap fetches Call the Map's races file and its manifest, and
fails the run if the races file's SHA-256 isn't the one listed.
legislators fetches the congress-legislators rosters of members now
serving and members who have left. ces fetches each CES survey year's
Harvard Dataverse record, with its license and file list; when Dataverse
can't be reached, last night's record stands in for the year, marked in
the manifest as reused, and with no stored record to stand in the fetch
fails as before. voteview fetches
Voteview's member scores for this Congress and the last (ideology.voteview). oth keeps only committees'
refunds to other committees (fec.kept_rows).

Files land at {raw_dir}/{cycle}/{key}/{file}, the same layout as
data/fec/, and {raw_dir}/manifest.json records each file's source,
SHA-256, line count and size. A zipped file's zip is kept beside it,
as FEC served it, with its own checksum, so the publish can store
the download in R2. Nothing is committed: pinning files in git stays
fec.refresh's job.

With --reuse-store, each FEC bulk file is checked first: if FEC's
Last-Modified (or ETag) and size match what last night's manifest
recorded, last night's stored copy is restored from the bucket in
place of a download. A file FEC gives no date and size for, or whose
stored copy has expired or fails its checksum, is downloaded as before.
"""

import argparse
import json
import logging
import os
import shutil
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Protocol
from zipfile import ZipFile

from bills import congressgov, govinfo, govinfo_texts
from fec.files import DIRECT_FILES, FILES, FecFile
from fec.refresh import fingerprint
from ideology import voteview
from lobbying import lda
from polls import ces
from results.files import FILES as RESULT_FILES
from results.files import LEGISLATORS, ROSTER_FILES
from schedule import house as house_schedule
from statements import fec_websites, live_pages, wayback
from votes import congress, house, senate
from votes.files import CONNECTION_FAILURES, refused, unpack, unpacked_count

# Each night fetches again this many of a House year's or Senate session's newest votes.
VOTES_REFETCHED = 25
# And this many of the newest House schedule weeks: a week's file changes until the week is over.
WEEKS_REFETCHED = 3

CALL_THE_MAP = "callthemap"
# The committee-to-committee file, kept only for its refunds to committees.
REFUNDS_KEY = "oth"


@dataclass(frozen=True)
class Source:
    """What the server said about a file: enough to tell, without downloading, that it hasn't changed."""

    last_modified: str | None
    etag: str | None
    bytes: int | None

    @property
    def comparable(self) -> bool:
        return self.bytes is not None and (self.last_modified is not None or self.etag is not None)


@dataclass(frozen=True)
class RawFile:
    key: str
    url: str
    path: str  # relative to the raw folder
    sha256: str
    rows: int  # lines in the file, a header line included; for a zip of vote files, the files in it
    bytes: int
    zip_path: str | None = None  # the zip as downloaded; None for files FEC serves unzipped
    zip_sha256: str | None = None
    zip_bytes: int | None = None
    source: Source | None = None  # FEC's headers for the download; None for other publishers
    reused_from: str | None = None  # the snapshot whose stored copy stood in for a download


class LastNight(Protocol):
    """The previous night's manifest and the stored copies it points at."""

    snapshot_id: str

    def find(self, key: str, url: str) -> dict | None:
        """The manifest entry for this key and URL, if last night fetched it."""
        ...

    def restore(self, entry: dict, raw_dir: Path) -> bool:
        """Put the entry's stored copy back at its path, checksums checked. False if it can't."""
        ...


class ChecksumMismatch(Exception):
    """A download disagrees with the checksum its publisher listed for it."""


class IncompleteDownload(Exception):
    """A download ended short of the size its server announced."""


def fetch_raw(
    keys: list[str],
    cycle: int,
    raw_dir: Path,
    last_night: LastNight | None = None,
    keep_others: bool = False,
) -> list[RawFile]:
    """Fetch these sources and write the manifest.

    keep_others keeps the manifest's entries for every other source, for a dry run that restored
    last night's downloads and fetches only what its change touches over them.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    kept = others_in_manifest(raw_dir, keys) if keep_others else []
    raw_files: list[RawFile] = []
    for key in keys:
        started = time.monotonic()
        outcome = "failed"
        try:
            fetched = fetch_key(key, cycle, raw_dir, last_night)
            raw_files.extend(fetched)
            outcome = f"completed; manifest_files={len(fetched)}"
        finally:
            logging.info("%s: %s in %.1f seconds", key, outcome, time.monotonic() - started)
    write_manifest(raw_dir, cycle, raw_files, kept)
    if last_night is not None:
        log_reuse(raw_files)
    return raw_files


def fetch_key(
    key: str, cycle: int, raw_dir: Path, last_night: LastNight | None = None
) -> list[RawFile]:
    if key in FILES or key in DIRECT_FILES:
        return [fetch_fec(key, cycle, raw_dir, last_night)]
    if key in (house.KEY, senate.KEY):
        return fetch_votes(key, cycle, raw_dir, date.today(), last_night)
    if key == house_schedule.KEY:
        return fetch_schedule(cycle, raw_dir, date.today(), last_night)
    if key == wayback.KEY:
        return fetch_campaign_captures(cycle, raw_dir, last_night)
    if key == fec_websites.KEY:
        return fetch_campaign_websites(cycle, raw_dir, last_night)
    if key == live_pages.KEY:
        return fetch_campaign_pages(cycle, raw_dir, last_night)
    if key == congressgov.KEY:
        return fetch_bills(cycle, raw_dir, date.today(), last_night)
    if key == govinfo.KEY:
        return fetch_govinfo_bills(cycle, raw_dir, date.today())
    if key == govinfo_texts.KEY:
        return fetch_govinfo_bill_texts(cycle, raw_dir, date.today())
    if key == lda.KEY:
        return fetch_lobbying(cycle, raw_dir, date.today(), last_night)
    return fetch_other(key, cycle, raw_dir, last_night)


def fetch_fec(key: str, cycle: int, raw_dir: Path, last_night: LastNight | None) -> RawFile:
    if last_night is not None:
        url = fec_url(key, cycle)
        reused = reuse(key, url, head(url), raw_dir, last_night)
        if reused is not None:
            return reused
    if key == REFUNDS_KEY:
        # Imported here: fec.kept_rows builds on this module.
        from fec.kept_rows import fetch_kept_rows

        return fetch_kept_rows(key, cycle, raw_dir)
    return fetch_one(key, cycle, raw_dir)


def fec_url(key: str, cycle: int) -> str:
    return FILES[key].url(cycle) if key in FILES else DIRECT_FILES[key].url(cycle)


def reuse(
    key: str, url: str, now: Source, raw_dir: Path, last_night: LastNight
) -> RawFile | None:
    """Last night's copy of an FEC file, when FEC says the file hasn't changed since."""
    entry = last_night.find(key, url)
    if not now.comparable:
        logging.info(f"{key}: FEC gave no date and size, so downloading")
        return None
    if entry is None or entry.get("source") is None:
        logging.info(f"{key}: no comparable copy in {last_night.snapshot_id}, so downloading")
        return None
    if Source(**entry["source"]) != now:
        logging.info(f"{key}: changed at FEC since {last_night.snapshot_id}, so downloading")
        return None
    if not last_night.restore(entry, raw_dir):
        logging.warning(f"{key}: unchanged, but the stored copy is gone or damaged, so downloading")
        return None
    path = raw_dir / entry["path"]
    zip_path = raw_dir / entry["zip_path"] if entry.get("zip_path") else None
    raw_file = describe(key, url, path, raw_dir, zip_path, now)
    logging.info(
        f"{key}: skipped, unchanged at FEC since {last_night.snapshot_id} "
        f"(Last-Modified {now.last_modified}, {now.bytes:,} bytes)"
    )
    return replace(raw_file, reused_from=last_night.snapshot_id)


def head(url: str) -> Source:
    """FEC's headers for the file now; an empty Source, so a download, when FEC won't say."""
    request = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(request) as response:
            return source_of(response.headers, None)
    except urllib.error.URLError as error:
        logging.warning(f"{url}: HEAD failed ({error})")
        return Source(last_modified=None, etag=None, bytes=None)


def source_of(headers: Mapping[str, str], received: int | None) -> Source:
    """The headers that identify a version of a file; received, when given, is the bytes read."""
    length = headers.get("Content-Length")
    announced = int(length) if length is not None else None
    if received is not None and announced is not None and received != announced:
        raise IncompleteDownload(f"got {received:,} of {announced:,} bytes")
    return Source(
        last_modified=headers.get("Last-Modified"),
        etag=headers.get("ETag"),
        bytes=announced if received is None else received,
    )


def log_reuse(raw_files: list[RawFile]) -> None:
    checked = [raw_file for raw_file in raw_files if raw_file.source is not None]
    skipped = sorted({raw_file.key for raw_file in checked if raw_file.reused_from})
    logging.info(
        f"skipped {len(skipped)} of {len({raw_file.key for raw_file in checked})} FEC downloads"
        + (f": {', '.join(skipped)}" if skipped else "")
    )


def fetch_other(
    key: str, cycle: int, raw_dir: Path, last_night: LastNight | None = None
) -> list[RawFile]:
    if key == CALL_THE_MAP:
        return fetch_call_the_map(cycle, raw_dir)
    if key == LEGISLATORS.key:
        return [
            describe(key, roster.url(), download(roster.url(), raw_dir / str(cycle) / key / roster.file_name), raw_dir)
            for roster in ROSTER_FILES
        ]
    if key == ces.KEY:
        return [fetch_ces_dataset(year, cycle, raw_dir, last_night) for year in ces.DATASETS]
    if key == voteview.KEY:
        return [fetch_voteview(congress, cycle, raw_dir) for congress in voteview.CONGRESSES]
    raise ValueError(f"{key}: not a file this fetch knows")


def fetch_voteview(congress: int, cycle: int, raw_dir: Path) -> RawFile:
    url = voteview.url(congress)
    return describe(voteview.KEY, url, download(url, voteview.path(raw_dir, cycle, congress)), raw_dir)


def fetch_ces_dataset(
    year: int, cycle: int, raw_dir: Path, last_night: LastNight | None = None
) -> RawFile:
    """One CES year's Dataverse record, logged with the license it carries.

    The records feed nothing published yet, so an unreachable Dataverse must
    not stop the night (Dec 22, 2026: a sustained 504 there failed the whole
    run at Fetch). Last night's record stands in, marked reused; with no
    stored record to stand in, the failure stands.
    """
    url = ces.dataset_url(year)
    path = ces.dataset_path(raw_dir, cycle, year)
    try:
        download_from(urllib.request.Request(url, headers=ces.HEADERS), path)
    except urllib.error.URLError as error:
        if isinstance(error, urllib.error.HTTPError):
            body = error.read(300).decode("utf-8", "replace")
            logging.error(f"CES {year}: {error.code} from {error.headers.get('Server')}: {body!r}")
        else:
            logging.error(f"CES {year}: Dataverse unreachable: {error.reason}")
        kept = kept_ces_dataset(year, url, raw_dir, last_night)
        if kept is None:
            raise
        return kept
    record = json.loads(path.read_text())
    logging.info(f"CES {year}: {ces.license_of(record)}")
    for line in ces.file_lines(record):
        logging.info(f"CES {year} file: {line}")
    return describe(ces.KEY, url, path, raw_dir)


def kept_ces_dataset(
    year: int, url: str, raw_dir: Path, last_night: LastNight | None
) -> RawFile | None:
    """Last night's record for a CES year Dataverse can't serve tonight, marked reused."""
    if last_night is None:
        return None
    entry = last_night.find(ces.KEY, url)
    if entry is None:
        logging.warning(f"CES {year}: no record in {last_night.snapshot_id} to stand in")
        return None
    if not last_night.restore(entry, raw_dir):
        logging.warning(f"CES {year}: {last_night.snapshot_id}'s stored record is gone or damaged")
        return None
    raw_file = describe(ces.KEY, url, raw_dir / entry["path"], raw_dir)
    logging.warning(
        f"CES {year}: keeping {last_night.snapshot_id}'s record; Dataverse is retried tomorrow"
    )
    return replace(raw_file, reused_from=last_night.snapshot_id)


def fetch_one(key: str, cycle: int, raw_dir: Path) -> RawFile:
    if key in FILES:
        path, zip_path, source = fetch_zipped(FILES[key], cycle, raw_dir)
        return describe(key, FILES[key].url(cycle), path, raw_dir, zip_path, source)
    url = DIRECT_FILES[key].url(cycle)
    target = raw_dir / str(cycle) / key / DIRECT_FILES[key].file_name
    source = download_from(url, target)
    return describe(key, url, target, raw_dir, source=source)


def fetch_call_the_map(cycle: int, raw_dir: Path) -> list[RawFile]:
    """The races file and Call the Map's own manifest, checked against each other.

    Call the Map can publish between the two downloads, so a
    mismatch is fetched once more before it fails.
    """
    races = RESULT_FILES["general"]
    races_url, manifest_url = races.url(cycle), races.manifest_url(cycle)
    folder = raw_dir / str(cycle) / CALL_THE_MAP
    for attempt in (1, 2):
        manifest_path = download(manifest_url, folder / "manifest.json")
        races_path = download(races_url, folder / races.file_name)
        listed = listed_sha256(manifest_path, races.file_name)
        fetched = fingerprint(races_path)
        if listed == fetched:
            return [
                describe(CALL_THE_MAP, races_url, races_path, raw_dir),
                describe(f"{CALL_THE_MAP}_manifest", manifest_url, manifest_path, raw_dir),
            ]
        logging.warning(f"Call the Map try {attempt}: races is {fetched}, its manifest lists {listed}")
    raise ChecksumMismatch(
        f"{races.file_name} is {fetched} but Call the Map's manifest lists {listed}"
    )


def fetch_votes(
    key: str, cycle: int, raw_dir: Path, today: date, last_night: LastNight | None = None
) -> list[RawFile]:
    """Every roll call of the Congress sitting today: one zip per House year or Senate session begun.

    Last night's zip, where the store still has it, is unpacked first, so only the newest votes are
    fetched again.
    """
    sitting = congress.current(today)
    return fetch_congress_votes(key, sitting, today, raw_dir / str(cycle) / key, raw_dir, last_night)


def fetch_congress_votes(
    key: str, number: int, today: date, folder: Path, raw_dir: Path, last_night: LastNight | None = None
) -> list[RawFile]:
    """One Congress's roll calls in one chamber, for each session begun by today, packed into folder."""
    raw_files: list[RawFile] = []
    for session, year in congress.sessions_begun(number, today):
        if key == house.KEY:
            url, target = house.year_url(year), folder / str(year)
        else:
            url, target = senate.session_url(number, session), folder / f"{number}_{session}"
        restored = restore_votes(key, url, raw_dir, last_night, VOTES_REFETCHED)
        try:
            if key == house.KEY:
                # A year that is over held at least one vote, whatever the Clerk answers tonight.
                known = restored or int(year < today.year)
                archive = house.fetch_year(year, target, known)
            else:
                archive = senate.fetch_session(number, session, target)
        except CONNECTION_FAILURES as error:
            kept = None if refused(error) else kept_votes(key, url, target, raw_dir, last_night)
            if kept is None:
                raise
            logging.warning(f"{kept.path}: keeping {kept.reused_from}'s votes, since {url} failed: {error}")
            raw_files.append(kept)
            continue
        if archive is not None:
            raw_files.append(describe_packed(key, url, archive, raw_dir))
    return raw_files


def kept_votes(
    key: str, url: str, folder: Path, raw_dir: Path, last_night: LastNight | None
) -> RawFile | None:
    """Last night's votes for a chamber's site that is down tonight, marked reused.

    They stand in for one night only: a second night in a row fails, so stale votes never pass unseen.
    """
    entry = last_night.find(key, url) if last_night is not None else None
    if last_night is None or entry is None or entry.get("reused_from"):
        return None
    # Tonight's partial fetch goes, so the build reads exactly the votes in the zip.
    shutil.rmtree(folder, ignore_errors=True)
    if restore_packed(key, url, raw_dir, last_night) is None:
        return None
    raw_file = describe_packed(key, url, raw_dir / entry["path"], raw_dir)
    return replace(raw_file, reused_from=last_night.snapshot_id)


def fetch_schedule(cycle: int, raw_dir: Path, today: date, last_night: LastNight | None = None) -> list[RawFile]:
    """Each week's House floor schedule of the Congress sitting today, through next week, in one zip."""
    sitting = congress.current(today)
    target = raw_dir / str(cycle) / house_schedule.KEY / str(sitting)
    url = f"https://docs.house.gov/billsthisweek/{{YYYYMMDD}}/{{YYYYMMDD}}.xml for the {sitting}th Congress"
    restore_votes(house_schedule.KEY, url, raw_dir, last_night, WEEKS_REFETCHED)
    first_day = date(congress.years(sitting)[0], 1, 3)
    archive = house_schedule.fetch_weeks(first_day, today + timedelta(days=7), target)
    return [] if archive is None else [describe_packed(house_schedule.KEY, url, archive, raw_dir)]


def fetch_campaign_captures(cycle: int, raw_dir: Path, last_night: LastNight | None = None) -> list[RawFile]:
    """The Internet Archive's capture list for each serving member's last campaign site, in one zip,
    last night's kept. Reads the saved roster and campaign websites, so it runs after legislators and
    campaign_websites.
    """
    url = f"{wayback.INDEX} for each serving member's last campaign site"
    restore_packed(wayback.KEY, url, raw_dir, last_night)
    roster = raw_dir / str(cycle) / LEGISLATORS.key / LEGISLATORS.file_name
    sites = wayback.campaign_sites(raw_dir, roster, wayback.read_sites())
    target = raw_dir / str(cycle) / wayback.KEY / "sites"
    archive = wayback.fetch_captures(sites, target)
    return [] if archive is None else [describe_packed(wayback.KEY, url, archive, raw_dir)]


def fetch_campaign_pages(cycle: int, raw_dir: Path, last_night: LastNight | None = None) -> list[RawFile]:
    """Our own copies of each serving member's campaign home and issues pages, in one zip, last
    night's kept. Reads the saved roster and campaign websites, so it runs after campaign_websites.
    """
    url = "https://{site}/ and its issues pages for each serving member's campaign site"
    restore_packed(live_pages.KEY, url, raw_dir, last_night)
    roster = raw_dir / str(cycle) / LEGISLATORS.key / LEGISLATORS.file_name
    sites = wayback.campaign_sites(raw_dir, roster, wayback.read_sites())
    folder = raw_dir / str(cycle) / live_pages.KEY / "sites"
    archive = live_pages.save_sites(sites, folder, live_pages.member_names(roster))
    return [] if archive is None else [describe_packed(live_pages.KEY, url, archive, raw_dir)]


def fetch_campaign_websites(cycle: int, raw_dir: Path, last_night: LastNight | None = None) -> list[RawFile]:
    """The FEC's record of each serving member's campaign committee, in one zip, last night's kept.

    Reads the roster and the candidate master already saved, so it runs after legislators and cn.
    """
    key = fec_websites.api_key()
    if key is None:
        logging.warning(f"{fec_websites.KEY} needs one of {', '.join(fec_websites.KEY_VARIABLES)} set; left out tonight")
        return []
    url = f"{fec_websites.API}/committee/{{id}}/ for each serving member's campaign committee"
    restore_packed(fec_websites.KEY, url, raw_dir, last_night)
    serving = fec_websites.serving_candidate_ids(raw_dir / str(cycle) / LEGISLATORS.key / LEGISLATORS.file_name)
    committees = fec_websites.principal_committees(raw_dir / str(cycle) / "cn" / "cn.txt", serving)
    folder = raw_dir / str(cycle) / fec_websites.KEY / "committees"
    archive = fec_websites.fetch_websites(committees, folder, key)
    return [describe_packed(fec_websites.KEY, url, archive, raw_dir)]


def restore_votes(key: str, url: str, raw_dir: Path, last_night: LastNight | None, refetched: int) -> int:
    """Last night's zip for these votes unpacked beside it, if the store still has it; the votes it held.

    Its newest files are dropped so they are fetched again: a correction to a vote tends to come
    within days of it.
    """
    entry = last_night.find(key, url) if last_night is not None else None
    if last_night is None or entry is None or not last_night.restore(entry, raw_dir):
        return 0
    archive = raw_dir / entry["path"]
    kept = sorted(unpack(archive).glob("*.xml"))
    for path in kept[-refetched:]:
        path.unlink()
    logging.info(f"{entry['path']}: {max(len(kept) - refetched, 0):,} files kept from {last_night.snapshot_id}")
    return len(kept)


def restore_packed(key: str, url: str, raw_dir: Path, last_night: LastNight | None) -> Path | None:
    """Last night's zip for this key and address unpacked beside it; None when the store lacks it."""
    entry = last_night.find(key, url) if last_night is not None else None
    if last_night is None or entry is None or not last_night.restore(entry, raw_dir):
        return None
    return unpack(raw_dir / entry["path"])


def fetch_bills(
    cycle: int, raw_dir: Path, today: date, last_night: LastNight | None = None
) -> list[RawFile]:
    """Congress.gov's record of every bill a saved roll call of the sitting Congress was on, in one zip.

    Reads the votes already saved, so it runs after house_votes and senate_votes. Closed Congresses'
    bills aren't fetched here: one call per bill is thousands of calls, so how to get them is still to
    be decided (Craig, Dec 8, 2026). CONGRESS_GOV_SAMPLE, set on a PR's dry run, fetches only that many.
    """
    api_key = os.environ.get(congressgov.API_KEY_VARIABLE)
    if not api_key:
        raise SystemExit(f"{congressgov.KEY} needs {congressgov.API_KEY_VARIABLE} set")
    sample = os.environ.get(congressgov.SAMPLE_VARIABLE)
    sitting = congress.current(today)
    keys = congressgov.bills_voted(raw_dir).get(sitting, set())
    url = congressgov.congress_url(sitting)
    if not sample:
        restore_packed(congressgov.KEY, url, raw_dir, last_night)
    folder = raw_dir / str(cycle) / congressgov.KEY / str(sitting)
    archive = congressgov.fetch_congress(
        sitting, keys, folder, api_key, int(sample) if sample else None
    )
    return [describe_packed(congressgov.KEY, url, archive, raw_dir)]


def fetch_govinfo_bills(cycle: int, raw_dir: Path, today: date) -> list[RawFile]:
    """GovInfo's Bill Status zips of the sitting Congress, one per bill type, each stored as downloaded.

    Reads the votes already saved, for the bills to fetch one by one where a zip isn't served, so it
    runs after house_votes and senate_votes.

    Closed Congresses come later, one small change at a time (Craig, Dec 8, 2026: start with the
    sitting Congress).
    """
    sitting = congress.current(today)
    folder = raw_dir / str(cycle) / govinfo.KEY / str(sitting)
    voted = congressgov.bills_voted(raw_dir).get(sitting, set())
    return [
        describe_packed(govinfo.KEY, url, archive, raw_dir)
        for url, archive in govinfo.fetch_congress(sitting, folder, voted)
    ]


def fetch_govinfo_bill_texts(cycle: int, raw_dir: Path, today: date) -> list[RawFile]:
    """GovInfo's BILLS zips of the sitting Congress, one per begun session and bill type, each
    stored as downloaded. Runs after govinfo_bills in the plan only by convention — the texts
    read no other source's files."""
    sitting = congress.current(today)
    folder = raw_dir / str(cycle) / govinfo_texts.KEY / str(sitting)
    return [
        describe_packed(govinfo_texts.KEY, url, archive, raw_dir)
        for url, archive in govinfo_texts.fetch_congress(sitting, folder, today)
    ]


def fetch_lobbying(
    cycle: int, raw_dir: Path, today: date, last_night: LastNight | None = None
) -> list[RawFile]:
    """Lobbying filings (LD-2) from lda.gov, one zip per filing quarter from lobbying.lda.SINCE_YEAR on.

    A quarter restored from last night gets only the filings posted since. LDA_SAMPLE_PAGES, set on a
    PR's dry run, fetches only that many pages of each quarter.
    """
    api_key = lda.api_key()
    sample = os.environ.get(lda.SAMPLE_VARIABLE)
    raw_files = []
    for year, period in lda.quarters(today):
        url = lda.quarter_url(year, period)
        folder = raw_dir / str(cycle) / lda.KEY / f"{year}_{period}"
        if not sample:
            restore_packed(lda.KEY, url, raw_dir, last_night)
        archive = lda.fetch_quarter(year, period, folder, api_key, int(sample) if sample else None)
        raw_files.append(describe_packed(lda.KEY, url, archive, raw_dir))
    return raw_files


def describe_packed(key: str, url: str, archive: Path, raw_dir: Path) -> RawFile:
    """A zip of vote or bill files, stored as it is; its rows count the files in it."""
    raw_file = RawFile(
        key=key,
        url=url,
        path=archive.relative_to(raw_dir).as_posix(),
        sha256=fingerprint(archive),
        rows=unpacked_count(archive),
        bytes=archive.stat().st_size,
    )
    logging.info(f"{raw_file.path}: {raw_file.rows:,} files, {raw_file.sha256[:8]}...")
    return raw_file


def listed_sha256(manifest_path: Path, file_name: str) -> str:
    files = json.loads(manifest_path.read_text())["files"]
    [entry] = [entry for entry in files if entry["path"] == file_name]
    return str(entry["sha256"])


def describe(
    key: str,
    url: str,
    path: Path,
    raw_dir: Path,
    zip_path: Path | None = None,
    source: Source | None = None,
) -> RawFile:
    raw_file = RawFile(
        key=key,
        url=url,
        path=path.relative_to(raw_dir).as_posix(),
        sha256=fingerprint(path),
        rows=sum(1 for _ in path.open("rb")),
        bytes=path.stat().st_size,
        zip_path=zip_path.relative_to(raw_dir).as_posix() if zip_path else None,
        zip_sha256=fingerprint(zip_path) if zip_path else None,
        zip_bytes=zip_path.stat().st_size if zip_path else None,
        source=source,
    )
    logging.info(f"{raw_file.path}: {raw_file.rows:,} lines, {raw_file.sha256[:8]}...")
    return raw_file


def fetch_zipped(fec_file: FecFile, cycle: int, raw_dir: Path) -> tuple[Path, Path, Source]:
    """The extracted file and the zip it came in, side by side, and FEC's headers for the zip."""
    target = raw_dir / str(cycle) / fec_file.key / fec_file.file_name(cycle)
    zip_target = target.with_name(fec_file.zip_name(cycle))
    source = download_from(fec_file.url(cycle), zip_target)
    with ZipFile(zip_target) as archive:
        archive.extract(fec_file.file_name(cycle), target.parent)
    return target, zip_target, source


def download(url: str, target: Path) -> Path:
    download_from(url, target)
    return target


def download_from(url: str | urllib.request.Request, target: Path) -> Source:
    """Download to target; the server's headers for what was downloaded."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url) as response, target.open("wb") as file:
        shutil.copyfileobj(response, file)
        headers = getattr(response, "headers", {})
    return source_of(headers, target.stat().st_size)


def others_in_manifest(raw_dir: Path, keys: list[str]) -> list[dict]:
    manifest = raw_dir / "manifest.json"
    if not manifest.exists():
        return []
    return [entry for entry in json.loads(manifest.read_text())["files"] if entry["key"] not in keys]


def write_manifest(
    raw_dir: Path, cycle: int, raw_files: list[RawFile], kept: list[dict] | None = None
) -> None:
    fresh = {raw_file.path for raw_file in raw_files} | {
        raw_file.zip_path for raw_file in raw_files if raw_file.zip_path
    }
    # A kept entry for a file fetched again tonight would check tonight's
    # bytes against last night's checksum: the callthemap_manifest key is
    # never itself fetched, so its stale entry survives the key filter.
    kept = [
        entry
        for entry in kept or []
        if entry["path"] not in fresh and entry.get("zip_path") not in fresh
    ]
    manifest = {
        "cycle": cycle,
        "fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": [*kept, *(asdict(raw_file) for raw_file in raw_files)],
    }
    (raw_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Fetch raw FEC files with a checksum manifest.")
    parser.add_argument("cycle", type=int)
    parser.add_argument("keys", nargs="+", choices=[*FILES, *DIRECT_FILES, CALL_THE_MAP, LEGISLATORS.key, house.KEY, senate.KEY, house_schedule.KEY, wayback.KEY, fec_websites.KEY, live_pages.KEY, congressgov.KEY, govinfo.KEY, govinfo_texts.KEY, lda.KEY, ces.KEY, voteview.KEY])
    parser.add_argument("--raw-dir", type=Path, default=Path("pipeline/.raw"))
    parser.add_argument(
        "--reuse-store",
        help="r2 or local:<dir>: restore an FEC file from last night's copy there when unchanged",
    )
    parser.add_argument(
        "--keep-others",
        action="store_true",
        help="keep the manifest's other sources (a restored night that a dry run fetches over)",
    )
    args = parser.parse_args()
    last_night = None
    if args.reuse_store:
        # Imported here: publish builds on fec, and a plain fetch needs no bucket.
        from publish.reuse import last_night_in

        last_night = last_night_in(args.reuse_store)
    fetch_raw(args.keys, args.cycle, args.raw_dir, last_night, args.keep_others)


if __name__ == "__main__":
    main()
