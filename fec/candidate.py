"""Candidates, as the domain sees them.

Nothing here knows the candidate master file exists. A Candidate
is built from facts; the reader that translates file rows into
Candidates is the only place raw FEC strings appear.
"""

import re
from dataclasses import dataclass
from enum import Enum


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


class Office(Enum):
    """The office a candidate seeks, as the file's office column states it."""

    HOUSE = ("H", "The U.S. House of Representatives.")
    SENATE = ("S", "The U.S. Senate.")
    PRESIDENT = ("P", "President of the United States.")

    def __init__(self, code: str, description: str) -> None:
        self.code = code
        self.description = description

    @classmethod
    def from_code(cls, code: str) -> "Office":
        for member in cls:
            if member.code == code:
                return member
        raise ValueError(f"Unknown office code: {code!r}")


@dataclass(frozen=True)
class Candidate:
    id: CandidateId
    name: str
    office: Office
    state: str
    district: str
    party: str
    election_year: int
