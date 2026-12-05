"""Benefit: tracked spending against a candidate's opponents.

Craig's decision, Dec 4, 2026: independent spending against a
candidate's opponents is part of that candidate's benefit. Only
the tracked committees' spending counts, and the only tracked
committee that spends against candidates is the United
Democracy Project, so the benefit is UDP's spending against
every opponent a candidate faced.

An attack is credited in the election it was filed under.
The itemized independent expenditure file records the
spender's own classification of each row, primary or general,
and the totals here are staged by it; a row filed under
neither counts toward the ballot its target appears on, and
nowhere until that ballot is loaded. The same attack dollar
can benefit more than one opponent in a multi-candidate race;
the filings name the spender and the target, and the race's
ballot names the opponents, so the credit is determined, not
guessed.
"""

from collections import defaultdict
from collections.abc import Iterable

from fec.candidate import CandidateId
from results.race import Stage


def opponent_benefit(
    udp_against: dict[CandidateId, dict[Stage, int]],
    ballots: Iterable[tuple[Stage, Iterable[CandidateId]]],
) -> dict[CandidateId, dict[CandidateId, int]]:
    """For each candidate, the UDP spending against each of
    their opponents, keyed by the opponent it was spent
    against. A candidate who appears on several ballots (a
    primary and the general) collects each race's benefit,
    each from that race's stage of spending."""
    benefit: dict[CandidateId, dict[CandidateId, int]] = defaultdict(dict)
    for stage, ballot in ballots:
        members = list(ballot)
        for candidate_id in members:
            for opponent_id in members:
                if opponent_id == candidate_id:
                    continue
                against = udp_against.get(opponent_id, {}).get(stage, 0)
                if against > 0:
                    theirs = benefit[candidate_id]
                    theirs[opponent_id] = theirs.get(opponent_id, 0) + against
    return benefit
