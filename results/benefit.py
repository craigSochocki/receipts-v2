"""Benefit: tracked spending against a candidate's opponents.

Craig's decision, Dec 4, 2026: independent spending against a
candidate's opponents is part of that candidate's benefit. Only
the tracked committees' spending counts, and the only tracked
committee that spends against candidates is the United
Democracy Project, so the benefit is UDP's spending against
every opponent a candidate faced, in the general election and
in any primary the project has loaded. The same attack dollar
can benefit more than one opponent in a multi-candidate race;
the filings name the spender and the target, and the race's
ballot names the opponents, so the credit is determined, not
guessed.
"""

from collections import defaultdict
from collections.abc import Iterable

from fec.candidate import CandidateId
from fec.candidate_money import CandidateMoney


def opponent_benefit(
    money: dict[CandidateId, CandidateMoney],
    ballots: Iterable[Iterable[CandidateId]],
) -> dict[CandidateId, dict[CandidateId, int]]:
    """For each candidate, the UDP spending against each of
    their opponents, keyed by the opponent it was spent against.
    A candidate who appears on several ballots (a primary and
    the general) collects the benefit from each race."""
    benefit: dict[CandidateId, dict[CandidateId, int]] = defaultdict(dict)
    for ballot in ballots:
        members = list(ballot)
        for candidate_id in members:
            for opponent_id in members:
                if opponent_id == candidate_id:
                    continue
                against = money[opponent_id].udp_against_cents
                if against > 0:
                    theirs = benefit[candidate_id]
                    theirs[opponent_id] = theirs.get(opponent_id, 0) + against
    return benefit
