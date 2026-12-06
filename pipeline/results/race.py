"""Election results: one Race is one contest for one seat.

The file's race-level facts live here: the seat the race fills,
the title it goes by, and its status. Every Result in a race
shares one Race instance, so a race's facts are stated once.
"""

from dataclasses import dataclass

from fec.candidate import Office, Party, State
from fec.coded_enum import CodedEnum


class Stage(CodedEnum):
    """Which election in the cycle the race belongs to."""

    GENERAL = ("general", "The general election.")
    PRIMARY = ("primary", "A party primary: its winner advances to the general election.")


@dataclass(frozen=True)
class Race:
    race_id: str
    state: State
    office: Office
    district: str  # as the FEC files it: "02"; Senate and at-large seats are "00"
    title: str  # the file's name for the race: "Louisiana 5th District"
    status: str  # the file's word for the race: called, counting, or final
    total_votes: int | None  # every candidate's votes together, as published
    stage: Stage = Stage.GENERAL
    party: Party | None = None  # a primary is one party's contest; a general is everyone's

    @property
    def seat(self) -> str:
        if self.office is Office.SENATE:
            return "Senate"
        return f"House {self.district}"
