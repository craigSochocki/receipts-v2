"""House roll calls from the Clerk's own vote files: one XML file per roll call.

The address is the one the Clerk publishes each vote under, read from its site on Dec 7, 2026:
https://clerk.house.gov/evs/{year}/roll{NNN}.xml, roll numbers counting from 1 each calendar year.
Each legislator carries a name-id in Bioguide's format, which is how votes join to members.
"""

import urllib.error
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree

from votes.files import fetch, fetch_each, pack

KEY = "house_votes"
SESSIONS = {"1st": 1, "2nd": 2}
# The Clerk's answer, with a 500, for a roll it doesn't have (seen Dec 29, 2026).
NO_SUCH_ROLL = b"The vote file could not be read."


@dataclass(frozen=True)
class Position:
    member_id: str  # the Clerk's name-id, a Bioguide ID
    party: str  # the letter the Clerk prints: D, R, I
    state: str
    position: str  # as filed: Yea, Nay, Aye, No, Present, Not Voting, or a name in a Speaker election


@dataclass(frozen=True)
class RollCall:
    congress: int
    session: int
    roll_number: int
    vote_date: date
    question: str
    vote_type: str
    result: str | None  # blank on a quorum call
    legis_num: str | None  # the measure voted on, as printed: "H R 6644"; None for a quorum call
    description: str | None
    amendment_number: str | None  # the Clerk's amendment-num, on a vote on an amendment
    amendment_author: str | None  # as printed: "Grothman of Wisconsin Part A Amendment No. 316"
    # The file's own totals; None when the file has no totals by vote, as in a Speaker election.
    yea_total: int | None
    nay_total: int | None
    present_total: int | None
    not_voting_total: int | None
    positions: tuple[Position, ...]


def roll_url(year: int, roll: int) -> str:
    return f"https://clerk.house.gov/evs/{year}/roll{roll:03d}.xml"


def read_roll_call(xml: bytes) -> RollCall:
    root = ElementTree.fromstring(xml)
    meta = root.find("vote-metadata")
    if root.tag != "rollcall-vote" or meta is None:
        raise ValueError("not a House roll-call vote file")
    totals = meta.find("vote-totals/totals-by-vote")
    return RollCall(
        congress=int(text(meta, "congress")),
        session=SESSIONS[text(meta, "session")],
        roll_number=int(text(meta, "rollcall-num")),
        vote_date=datetime.strptime(text(meta, "action-date"), "%d-%b-%Y").date(),
        question=text(meta, "vote-question"),
        vote_type=text(meta, "vote-type"),
        result=optional_text(meta, "vote-result"),
        legis_num=optional_text(meta, "legis-num"),
        description=optional_text(meta, "vote-desc"),
        amendment_number=optional_text(meta, "amendment-num"),
        amendment_author=optional_text(meta, "amendment-author"),
        yea_total=total(totals, "yea-total"),
        nay_total=total(totals, "nay-total"),
        present_total=total(totals, "present-total"),
        not_voting_total=total(totals, "not-voting-total"),
        positions=tuple(read_position(vote) for vote in root.iterfind("vote-data/recorded-vote")),
    )


def read_position(recorded_vote: ElementTree.Element) -> Position:
    legislator = recorded_vote.find("legislator")
    if legislator is None:
        raise ValueError("a recorded vote with no legislator")
    return Position(
        member_id=legislator.attrib["name-id"],
        party=legislator.attrib["party"],
        state=legislator.attrib["state"],
        position=text(recorded_vote, "vote"),
    )


def text(element: ElementTree.Element, path: str) -> str:
    value = optional_text(element, path)
    if value is None:
        raise ValueError(f"the vote file has no {path}")
    return value


def optional_text(element: ElementTree.Element, path: str) -> str | None:
    found = element.find(path)
    words = (found.text or "").split() if found is not None else []
    return " ".join(words) or None


def total(totals: ElementTree.Element | None, path: str) -> int | None:
    return None if totals is None else int(text(totals, path))


def fetch_roll(year: int, roll: int) -> bytes | None:
    """The roll's file, or None when the Clerk has no such roll yet."""
    try:
        body = fetch(roll_url(year, roll))
    except urllib.error.HTTPError as error:
        if error.code == 500 and error.read().startswith(NO_SUCH_ROLL):
            return None
        raise
    if body is None:
        return None
    try:
        read_roll_call(body)
    except (ElementTree.ParseError, ValueError):
        return None
    return body


def latest_roll(exists: Callable[[int], bool]) -> int:
    """The highest roll number that exists, 0 when none does. Rolls run 1, 2, 3... with no gaps."""
    if not exists(1):
        return 0
    low, high = 1, 2
    while exists(high):
        low, high = high, high * 2
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if exists(middle) else (low, middle)
    return low


def fetch_year(year: int, folder: Path, at_least: int = 0) -> Path | None:
    """Every roll call of the year, saved as the Clerk serves them and packed into one zip.

    Rolls already in the folder, as when last night's zip was restored there, are not fetched again.
    None before the year's first roll call. Raises when the Clerk serves fewer rolls than at_least, the
    number known to exist: its answer for a missing roll can also mean it can't read its files just now.
    """
    seen: dict[int, bytes] = {}

    def saved(roll: int) -> Path:
        return folder / f"roll{roll:03d}.xml"

    def exists(roll: int) -> bool:
        if saved(roll).exists():
            return True
        body = fetch_roll(year, roll)
        if body is not None:
            seen[roll] = body
        return body is not None

    newest = latest_roll(exists)
    if newest < at_least:
        raise ConnectionError(f"the Clerk serves {newest} rolls of {year}, but {at_least} are known")
    if newest == 0:
        return None
    folder.mkdir(parents=True, exist_ok=True)

    def save(roll: int) -> Path:
        saved(roll).write_bytes(seen.get(roll) or fetch_required(year, roll))
        return saved(roll)

    fetch_each([roll for roll in range(1, newest + 1) if not saved(roll).exists()], save)
    return pack(folder)


def fetch_required(year: int, roll: int) -> bytes:
    body = fetch_roll(year, roll)
    if body is None:
        raise FileNotFoundError(f"{roll_url(year, roll)} is missing, though a later roll exists")
    return body


def year_url(year: int) -> str:
    """The pattern of the year's roll addresses, for the manifest of a packed year."""
    return f"https://clerk.house.gov/evs/{year}/roll{{NNN}}.xml"


def read_saved(raw_dir: Path) -> list[tuple[RollCall, str]]:
    """Every roll call saved, this Congress's and closed ones, with the Clerk address it came from.

    A roll saved in two places, as when a closed Congress is fetched again, is read once.
    """
    paths: dict[tuple[int, int], Path] = {}
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/roll*.xml")):
        paths.setdefault((int(path.parent.name), int(path.stem.removeprefix("roll"))), path)
    return [
        (read_roll_call(path.read_bytes()), roll_url(year, roll))
        for (year, roll), path in sorted(paths.items())
    ]
