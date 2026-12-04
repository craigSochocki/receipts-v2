"""Election results: one Result is one candidate in one race.

Votes are the states' published counts, unofficial until each
state certifies. A count can be missing: a race can be called
for a candidate before any count is published for them, so
votes is None rather than a made-up zero.
"""

from dataclasses import dataclass

from fec.candidate import Office, Party, State
from fec.coded_enum import CodedEnum


class Outcome(CodedEnum):
    """How a candidacy ended, in the file's own words.

    The file names only the winner; everyone else's outcome is
    blank, which in a decided race means they lost. A race with
    no winner yet marks its candidates not final instead.
    """

    WON = ("won", "The candidate won the race.")
    LOST = ("", "The candidate did not win the race.")
    NOT_FINAL = ("not_final", "The race has no winner yet.")


@dataclass(frozen=True)
class Result:
    state: State
    office: Office
    district: str  # as the FEC files it: "02"; Senate and at-large seats are "00"
    name: str
    party: Party
    votes: int | None
    outcome: Outcome
    reason: str  # the file's word for an undecided race: a runoff, a recount
    status: str  # the file's word for the race: called, counting, or final

    @property
    def won(self) -> bool:
        return self.outcome is Outcome.WON
