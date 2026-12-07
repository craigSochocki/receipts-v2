"""House roll calls from the Clerk's own vote files: one XML file per roll call.

The address is the one the Clerk publishes each vote under, read from its site on Dec 7, 2026:
https://clerk.house.gov/evs/{year}/roll{NNN}.xml, roll numbers counting from 1 each calendar year.
Each legislator carries a name-id in Bioguide's format, which is how votes join to members.
"""

import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree

KEY = "house_votes"
SESSIONS = {"1st": 1, "2nd": 2}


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
        with urllib.request.urlopen(roll_url(year, roll)) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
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


def fetch_latest(cycle: int, raw_dir: Path, count: int, today: date) -> list[Path]:
    """The year's newest roll calls, saved as the Clerk serves them.

    Early January has no rolls yet, so the year before stands in until the first one.
    """
    for year in (today.year, today.year - 1):
        if rolls := newest_rolls(year, count):
            folder = raw_dir / str(cycle) / KEY / str(year)
            folder.mkdir(parents=True, exist_ok=True)
            return [save(folder / f"roll{roll:03d}.xml", body) for roll, body in sorted(rolls.items())]
    return []


def newest_rolls(year: int, count: int) -> dict[int, bytes]:
    """The last count roll files of the year by roll number, each read once."""
    seen: dict[int, bytes] = {}

    def exists(roll: int) -> bool:
        body = fetch_roll(year, roll)
        if body is not None:
            seen[roll] = body
        return body is not None

    newest = latest_roll(exists)
    wanted = range(max(1, newest - count + 1), newest + 1)
    return {roll: seen.get(roll) or fetch_required(year, roll) for roll in wanted}


def fetch_required(year: int, roll: int) -> bytes:
    body = fetch_roll(year, roll)
    if body is None:
        raise FileNotFoundError(f"{roll_url(year, roll)} vanished between two requests")
    return body


def save(path: Path, body: bytes) -> Path:
    path.write_bytes(body)
    return path


def read_cycle(raw_dir: Path, cycle: int) -> list[tuple[RollCall, str]]:
    """Every roll call fetched for the cycle, with the Clerk address it came from."""
    roll_calls = []
    for path in sorted((raw_dir / str(cycle)).glob(f"{KEY}/*/roll*.xml")):
        year, roll = int(path.parent.name), int(path.stem.removeprefix("roll"))
        roll_calls.append((read_roll_call(path.read_bytes()), roll_url(year, roll)))
    return roll_calls
