"""Election results: one Result is one candidate in one race.

Votes are the states' published counts, unofficial until each
state certifies. A count can be missing: a race can be called
for a candidate before any count is published for them, so
votes is None rather than a made-up zero.
"""

from dataclasses import dataclass

from fec.candidate import Office


@dataclass(frozen=True)
class Result:
    state: str
    office: Office
    district: str  # as the FEC files it: "02"; Senate and at-large seats are "00"
    name: str
    party: str  # the file's one-letter code, as published
    votes: int | None
    won: bool
    status: str  # the file's word for the race: called, counting, or final
