"""Senate roll calls from the Senate's own vote files: one XML file per vote, listed in a menu per session.

The addresses are the ones senate.gov publishes, read from its site on Dec 8, 2026:
https://www.senate.gov/legislative/LIS/roll_call_lists/vote_menu_{congress}_{session}.xml lists a session's
votes, and https://www.senate.gov/legislative/LIS/roll_call_votes/vote{congress}{session}/
vote_{congress}_{session}_{NNNNN}.xml is each vote. Senators carry an lis_member_id (S428), not a Bioguide ID;
congress-legislators maps one to the other.
"""

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree

from votes.files import fetch, fetch_each, pack

KEY = "senate_votes"
LIS = "https://www.senate.gov/legislative/LIS"


@dataclass(frozen=True)
class Position:
    member_id: str  # the Senate's lis_member_id
    party: str  # the letter the Senate prints: D, R, I
    state: str
    position: str  # as filed: Yea, Nay, Present, Not Voting, or Guilty and Not Guilty in an impeachment trial


@dataclass(frozen=True)
class RollCall:
    congress: int
    session: int
    roll_number: int
    vote_date: date
    modified_at: datetime  # a later modify_date means the Senate corrected the file
    question: str
    title: str | None
    result: str
    majority_requirement: str | None
    # The measure voted on. A nomination has a PN number here; an en bloc vote lists only its first measure.
    document_type: str | None  # as printed: "H.J.Res.", "S.", "PN"
    document_number: str | None
    document_name: str | None  # "H.J.Res. 213"
    amendment_number: str | None  # "S.Amdt. 1234", blank when the vote is not on an amendment
    # What the amendment amends: a document ("H.R. 1"), or another amendment for a second-degree one.
    amendment_to_document_number: str | None
    amendment_to_amendment_number: str | None
    amendment_purpose: str | None
    yea_total: int
    nay_total: int
    present_total: int
    not_voting_total: int  # the file's absent count
    # The Vice President's vote when it broke a tie; not in the members list, so not a position row.
    tie_breaker_by: str | None
    tie_breaker_vote: str | None
    positions: tuple[Position, ...]


def menu_url(congress: int, session: int) -> str:
    return f"{LIS}/roll_call_lists/vote_menu_{congress}_{session}.xml"


def vote_url(congress: int, session: int, roll: int) -> str:
    return f"{LIS}/roll_call_votes/vote{congress}{session}/vote_{congress}_{session}_{roll:05d}.xml"


def read_menu(xml: bytes) -> list[int]:
    """The session's vote numbers, as its menu lists them."""
    root = ElementTree.fromstring(xml)
    if root.tag != "vote_summary":
        raise ValueError("not a Senate vote menu")
    return sorted(int(number.text or "") for number in root.iter("vote_number"))


def read_roll_call(xml: bytes) -> RollCall:
    root = ElementTree.fromstring(xml)
    if root.tag != "roll_call_vote":
        raise ValueError("not a Senate roll-call vote file")
    tie_breaker_vote = optional_text(root, "tie_breaker/tie_breaker_vote")
    return RollCall(
        congress=int(text(root, "congress")),
        session=int(text(root, "session")),
        roll_number=int(text(root, "vote_number")),
        vote_date=timestamp(text(root, "vote_date")).date(),
        modified_at=timestamp(text(root, "modify_date")),
        question=text(root, "question"),
        title=optional_text(root, "vote_title"),
        result=text(root, "vote_result"),
        majority_requirement=optional_text(root, "majority_requirement"),
        document_type=optional_text(root, "document/document_type"),
        document_number=optional_text(root, "document/document_number"),
        document_name=optional_text(root, "document/document_name"),
        amendment_number=optional_text(root, "amendment/amendment_number"),
        amendment_to_document_number=optional_text(root, "amendment/amendment_to_document_number"),
        amendment_to_amendment_number=optional_text(root, "amendment/amendment_to_amendment_number"),
        amendment_purpose=optional_text(root, "amendment/amendment_purpose"),
        yea_total=count(root, "yeas"),
        nay_total=count(root, "nays"),
        present_total=count(root, "present"),
        not_voting_total=count(root, "absent"),
        tie_breaker_by=optional_text(root, "tie_breaker/by_whom") if tie_breaker_vote else None,
        tie_breaker_vote=tie_breaker_vote,
        positions=tuple(read_position(member) for member in root.iterfind("members/member")),
    )


def read_position(member: ElementTree.Element) -> Position:
    return Position(
        member_id=text(member, "lis_member_id"),
        party=text(member, "party"),
        state=text(member, "state"),
        position=text(member, "vote_cast"),
    )


def timestamp(value: str) -> datetime:
    """'December 3, 2026, 05:19 PM'; the Senate sometimes prints two spaces before the time."""
    return datetime.strptime(" ".join(value.split()), "%B %d, %Y, %I:%M %p")


def count(root: ElementTree.Element, name: str) -> int:
    """A blank count is none cast: the Senate prints <present/> when no one voted present."""
    return int(optional_text(root, f"count/{name}") or 0)


def text(element: ElementTree.Element, path: str) -> str:
    value = optional_text(element, path)
    if value is None:
        raise ValueError(f"the vote file has no {path}")
    return value


def optional_text(element: ElementTree.Element, path: str) -> str | None:
    found = element.find(path)
    words = (found.text or "").split() if found is not None else []
    return " ".join(words) or None


def session_rolls(congress: int, session: int) -> list[int]:
    menu = fetch(menu_url(congress, session))
    return read_menu(menu) if menu is not None else []


def fetch_session(congress: int, session: int, folder: Path) -> Path | None:
    """Every vote of the session, saved as the Senate serves them and packed into one zip.

    Votes already in the folder, as when last night's zip was restored there, are not fetched again.
    None before the session's first vote.
    """
    rolls = session_rolls(congress, session)
    if not rolls:
        return None
    folder.mkdir(parents=True, exist_ok=True)
    missing = [roll for roll in rolls if not (folder / file_name(congress, session, roll)).exists()]
    fetch_each(missing, lambda roll: save_vote(folder, congress, session, roll))
    return pack(folder)


def save_vote(folder: Path, congress: int, session: int, roll: int) -> Path:
    url = vote_url(congress, session, roll)
    body = fetch(url)
    if body is None:
        raise FileNotFoundError(f"{url} is on the session's menu but not served")
    try:
        read_roll_call(body)
    except ElementTree.ParseError as error:
        raise ValueError(f"{url} is not well-formed XML: {error}") from error
    path = folder / file_name(congress, session, roll)
    path.write_bytes(body)
    return path


def file_name(congress: int, session: int, roll: int) -> str:
    return vote_url(congress, session, roll).rsplit("/", 1)[1]


def session_url(congress: int, session: int) -> str:
    """The pattern of the session's vote addresses, for the manifest of a packed session."""
    return vote_url(congress, session, 0).replace("00000", "{NNNNN}")


def url_of(path: Path) -> str:
    """The senate.gov address a saved vote file came from, read back from its name."""
    _, congress, session, roll = path.stem.split("_")
    return vote_url(int(congress), int(session), int(roll))


def read_saved(raw_dir: Path) -> list[tuple[RollCall, str]]:
    """Every roll call saved, this Congress's and closed ones, with the senate.gov address it came from.

    A vote saved in two places, as when a closed Congress is fetched again, is read once.
    """
    paths: dict[str, Path] = {}
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/vote_*.xml")):
        paths.setdefault(path.name, path)
    return [(read_roll_call(path.read_bytes()), url_of(path)) for _, path in sorted(paths.items())]
