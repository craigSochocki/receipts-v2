"""Election results: one Result is one candidate in one race.

Votes are the states' published counts, unofficial until each
state certifies. A count can be missing: a race can be called
for a candidate before any count is published for them, so
votes, the share, and the race's total are None rather than
made-up zeroes.
"""

from dataclasses import dataclass
from decimal import Decimal

from fec.candidate import Party
from fec.coded_enum import CodedEnum
from results.race import Race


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
    race: Race
    name: str  # the candidate's name as published on the ballot
    party: Party
    votes: int | None
    share_pct: Decimal | None  # the candidate's share of the race, as published
    outcome: Outcome
    reason: str  # the file's word for an undecided race: a runoff, a recount

    @property
    def won(self) -> bool:
        return self.outcome is Outcome.WON
