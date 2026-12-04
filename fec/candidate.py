"""Candidates, as the domain sees them.

Nothing here knows the candidate master file exists. A Candidate
is built from facts; the reader that translates file rows into
Candidates is the only place raw FEC strings appear.
"""

import re
from dataclasses import dataclass
from typing import Self

from fec.coded_enum import CodedEnum
from fec.name_overrides import DISPLAY_NAME_OVERRIDES


@dataclass(frozen=True)
class CandidateId:
    """An FEC candidate ID: nine characters, in one of two shapes.

    House and Senate IDs carry the state: H0AL01055 is H, a digit,
    AL, then five more characters. Presidential IDs are a P
    followed by eight digits: P00001099. The ID does not say which
    office the candidate seeks now (a House ID can sit on a Senate
    row), so the office lives on the Candidate, not here.
    """

    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[HS]\d[A-Z]{2}[0-9A-Z]{5}|P\d{8}", self.value):
            raise ValueError(f"Not a candidate ID: {self.value!r}")


class Office(CodedEnum):
    """The office a candidate seeks, as the file's office column states it."""

    HOUSE = ("H", "The U.S. House of Representatives.")
    SENATE = ("S", "The U.S. Senate.")
    PRESIDENT = ("P", "President of the United States.")


class Party(CodedEnum):
    """The party a candidate files under, as the party column states it."""

    DEMOCRATIC = ("DEM", "The Democratic Party.")
    REPUBLICAN = ("REP", "The Republican Party.")
    INDEPENDENT = ("IND", "Filed as an independent.")
    LIBERTARIAN = ("LIB", "The Libertarian Party.")
    GREEN = ("GRE", "The Green Party.")
    DEMOCRATIC_FARMER_LABOR = ("DFL", "The Democratic-Farmer-Labor Party, Minnesota's Democratic party.")
    OTHER = ("OTH", "Another party, as filed.")
    UNKNOWN = ("", "No party stated.")

    @classmethod
    def from_filing(cls, code: str) -> Self:
        # The party column is typed by each filer, so alongside
        # the parties above it carries dozens of one-off codes.
        # A code with no member here is another party as filed,
        # not an error; a blank is no party stated.
        for member in cls:
            if member.code == code:
                return member
        return cls.OTHER


class State(CodedEnum):
    """The state a race is in, as the files' state column states it."""

    ALABAMA = ("AL", "Alabama.")
    ALASKA = ("AK", "Alaska.")
    ARIZONA = ("AZ", "Arizona.")
    ARKANSAS = ("AR", "Arkansas.")
    CALIFORNIA = ("CA", "California.")
    COLORADO = ("CO", "Colorado.")
    CONNECTICUT = ("CT", "Connecticut.")
    DELAWARE = ("DE", "Delaware.")
    DISTRICT_OF_COLUMBIA = ("DC", "District of Columbia.")
    FLORIDA = ("FL", "Florida.")
    GEORGIA = ("GA", "Georgia.")
    HAWAII = ("HI", "Hawaii.")
    IDAHO = ("ID", "Idaho.")
    ILLINOIS = ("IL", "Illinois.")
    INDIANA = ("IN", "Indiana.")
    IOWA = ("IA", "Iowa.")
    KANSAS = ("KS", "Kansas.")
    KENTUCKY = ("KY", "Kentucky.")
    LOUISIANA = ("LA", "Louisiana.")
    MAINE = ("ME", "Maine.")
    MARYLAND = ("MD", "Maryland.")
    MASSACHUSETTS = ("MA", "Massachusetts.")
    MICHIGAN = ("MI", "Michigan.")
    MINNESOTA = ("MN", "Minnesota.")
    MISSISSIPPI = ("MS", "Mississippi.")
    MISSOURI = ("MO", "Missouri.")
    MONTANA = ("MT", "Montana.")
    NEBRASKA = ("NE", "Nebraska.")
    NEVADA = ("NV", "Nevada.")
    NEW_HAMPSHIRE = ("NH", "New Hampshire.")
    NEW_JERSEY = ("NJ", "New Jersey.")
    NEW_MEXICO = ("NM", "New Mexico.")
    NEW_YORK = ("NY", "New York.")
    NORTH_CAROLINA = ("NC", "North Carolina.")
    NORTH_DAKOTA = ("ND", "North Dakota.")
    OHIO = ("OH", "Ohio.")
    OKLAHOMA = ("OK", "Oklahoma.")
    OREGON = ("OR", "Oregon.")
    PENNSYLVANIA = ("PA", "Pennsylvania.")
    RHODE_ISLAND = ("RI", "Rhode Island.")
    SOUTH_CAROLINA = ("SC", "South Carolina.")
    SOUTH_DAKOTA = ("SD", "South Dakota.")
    TENNESSEE = ("TN", "Tennessee.")
    TEXAS = ("TX", "Texas.")
    UTAH = ("UT", "Utah.")
    VERMONT = ("VT", "Vermont.")
    VIRGINIA = ("VA", "Virginia.")
    WASHINGTON = ("WA", "Washington.")
    WEST_VIRGINIA = ("WV", "West Virginia.")
    WISCONSIN = ("WI", "Wisconsin.")
    WYOMING = ("WY", "Wyoming.")
    AMERICAN_SAMOA = ("AS", "American Samoa.")
    GUAM = ("GU", "Guam.")
    NORTHERN_MARIANA_ISLANDS = ("MP", "Northern Mariana Islands.")
    PUERTO_RICO = ("PR", "Puerto Rico.")
    US_VIRGIN_ISLANDS = ("VI", "U.S. Virgin Islands.")
    UNITED_STATES = ("US", "A nationwide race, such as the presidency.")
    UNKNOWN = ("", "No state stated.")

    @classmethod
    def from_filing(cls, code: str) -> Self:
        # The state column is typed by each filer. The set of
        # states is closed, so a code with no member here is not
        # another state; it is a state this project cannot name,
        # and folds into UNKNOWN rather than failing the read.
        for member in cls:
            if member.code == code:
                return member
        return cls.UNKNOWN


# Courtesy titles, degrees, and ranks as filed (HON, MR, SEN,
# REP, MD, COMMANDER USN), compared in the plain form _plain
# produces. They ride along in the name field but are not part
# of the name.
_TITLES_AND_CREDENTIALS = frozenset({
    "HON", "MR", "MRS", "MS", "DR", "SEN", "REP",
    "MD", "DDS", "PHD", "ESQ", "FACS", "JD",
    "RET", "LTC", "COL", "MAJ", "GEN", "CAPT", "CPT", "SGT", "LT",
    "ADM", "COMMANDER", "USA", "USN", "USMC", "USAF", "USCG",
})

# Generational suffixes and how they are written. A bare V is not
# one: in this file it is a middle initial every time it appears.
_SUFFIXES = {"JR": "Jr.", "SR": "Sr.", "II": "II", "III": "III", "IV": "IV"}


def _plain(token: str) -> str:
    """A filed token reduced to its letters, for comparing it to known words."""
    return re.sub(r"[^A-Z]", "", token.upper())


def _case_token(token: str) -> str:
    parts = re.split(r"([-'])", token)
    cased = []
    for part in parts:
        if part in ("-", "'") or not part:
            cased.append(part)
            continue
        lowered = part.lower()
        if lowered.startswith("mc") and len(lowered) > 2:
            cased.append("Mc" + lowered[2:].capitalize())
        else:
            cased.append(lowered.capitalize())
    return "".join(cased)


def _without_parens(text: str) -> str:
    return re.sub(r"\([^)]*\)", " ", text)


def _looks_like_a_name(word: str) -> bool:
    letters = _plain(word)
    return len(letters) >= 2 and any(vowel in letters for vowel in "AEIOU")


def _filed_nickname(given_part: str, surname_tokens: list[str]) -> str | None:
    """The name the candidate goes by, when the filing itself states it.

    Filings carry it in quotes (FRANCIS X "FRANK") or parentheses
    (G. WILLIAM (BILL)). Parentheses also carry initials and
    credentials, (J.D.) and (RET.), which are not nicknames: a
    nickname here is a single word, not a credential, with a vowel.
    """
    quoted = re.search(r'"([^"]+)"', given_part)
    parens = re.search(r"\(([^)]*)\)", given_part)
    content = quoted.group(1) if quoted else parens.group(1) if parens else None
    if content is None:
        return None
    tokens = content.split()
    if tokens and surname_tokens and _plain(tokens[-1]) == _plain(surname_tokens[-1]):
        tokens = tokens[:-1]
    if len(tokens) != 1:
        return None
    word = tokens[0]
    if _plain(word) in _TITLES_AND_CREDENTIALS or not _looks_like_a_name(word):
        return None
    return word


def _given_tokens(given_part: str) -> list[str]:
    tokens: list[str] = []
    for token in _without_parens(given_part).replace('"', " ").split():
        plain = _plain(token)
        if not plain or plain in _TITLES_AND_CREDENTIALS:
            continue
        if tokens and _plain(tokens[-1]) == plain:
            continue
        tokens.append(token)
    if len(tokens) >= 3 and _plain(tokens[0]) == _plain(tokens[-1]):
        tokens.pop()
    if len(tokens) >= 2 and len(_plain(tokens[0])) == 1 and len(_plain(tokens[1])) >= 2:
        # A leading initial is the name they do not use: H MORGAN
        # Griffith files that way because he goes by Morgan.
        tokens.pop(0)
    return tokens


@dataclass(frozen=True)
class Candidate:
    id: CandidateId
    name: str
    office: Office
    state: State
    district: str
    party: Party
    election_year: int

    @property
    def display_name(self) -> str:
        """The candidate's name as they present it, built from the filing.

        Craig's call, Dec 3, 2026: natural order and ordinary
        casing, and the common name when the filing itself carries
        it, in quotes, in parentheses, or behind a leading initial.
        Titles and credentials are dropped, a generational suffix
        moves to the end, and a token the form repeated shows once.
        The filed name on `name` never changes; this is how it is
        shown, not a different fact. The override list in
        fec/name_overrides.py wins over the rule for the names it
        covers.
        """
        override = DISPLAY_NAME_OVERRIDES.get(self.id.value)
        if override is not None:
            return override
        filed = self.name.strip()
        if not filed:
            return ""
        if "," not in filed:
            return " ".join(_case_token(token) for token in filed.split())
        surname_part, _, rest = filed.partition(",")
        segments = rest.split(",")

        surname_tokens = _without_parens(surname_part).split()
        suffix = None
        if surname_tokens and _plain(surname_tokens[-1]) in _SUFFIXES:
            suffix = _SUFFIXES[_plain(surname_tokens.pop())]
        for segment in segments[1:]:
            for token in segment.split():
                if suffix is None and _plain(token) in _SUFFIXES:
                    suffix = _SUFFIXES[_plain(token)]

        nickname = _filed_nickname(segments[0], surname_tokens)
        if nickname is not None:
            given = _case_token(nickname)
        else:
            given_tokens = _given_tokens(segments[0])
            if suffix is None and given_tokens and _plain(given_tokens[-1]) in _SUFFIXES:
                suffix = _SUFFIXES[_plain(given_tokens.pop())]
            if given_tokens == surname_tokens:
                given_tokens = []
            given = " ".join(_case_token(token) for token in given_tokens)
        surname = " ".join(_case_token(token) for token in surname_tokens)
        return " ".join(part for part in (given, surname, suffix) if part)
