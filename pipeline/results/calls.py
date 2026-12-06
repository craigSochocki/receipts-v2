"""Races called by hand, ahead of the pinned file.

The general results file still shows these races as undecided.
Each entry records a call by the Associated Press on a completed
recount, entered on Craig's decision as an interim step: the
race is called, not yet certified. When the publisher's file
catches up at certification, the entry comes out.

Keyed by race ID. The winner is named exactly as published on
the ballot, and the votes are the recount's, for the candidates
the recount reported; a candidate it did not report keeps the
filed count.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Call:
    winner: str  # the winner's name exactly as published on the ballot
    votes: dict[str, int]  # the recount's votes, by ballot name


CALLS: dict[str, Call] = {
    # Minnesota 1st District: the file shows the race counting,
    # pre-recount. The hand recount finished and the Associated
    # Press called the race for Jake Johnson on Dec 3, 2026,
    # with NBC News and Decision Desk HQ concurring: Johnson
    # 163,154, Brad Finstad 162,837. Finstad has not conceded
    # and challenged 103 ballots; the State Canvassing Board
    # meets Dec 8, 2026 to review them and certify. Entered on
    # Craig's decision, Dec 4, 2026.
    "MN-01": Call(
        winner="Jake Johnson",
        votes={"Jake Johnson": 163_154, "Brad Finstad": 162_837},
    ),
}
