"""Benefit: tracked spending against a candidate's opponents.

Craig's decision, Dec 4, 2026: independent spending against a
candidate's opponents is part of that candidate's benefit. Only
the tracked committees' spending counts, and the only tracked
committee that spends against candidates is the United
Democracy Project, so the benefit is UDP's spending against
the opponents a candidate faced.

An attack is credited in the election it was filed under.
The itemized independent expenditure file records the
spender's own classification of each row, primary or general,
and the totals here are staged by it; a row filed under
neither counts toward the ballot its target appears on, and
nowhere until that ballot is loaded.

The credit goes to the target's strongest opponent in the
race, the other candidate with the most votes (Craig's call,
Dec 5, 2026): spending against a leader is spent to elect the
opponent who could actually take the seat, not every name on
the ballot. In the 2026 Michigan primary, the $20.1M against
El-Sayed was Stevens' benefit, not the benefit of a candidate
who took 4% of the vote.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping

from fec.candidate import CandidateId
from results.race import Stage


def opponent_benefit(
    udp_against: dict[CandidateId, dict[Stage, int]],
    ballots: Iterable[tuple[Stage, Mapping[CandidateId, int]]],
) -> dict[CandidateId, dict[CandidateId, int]]:
    """For each candidate, the UDP spending against the
    opponents they were the strongest opponent of, keyed by
    the opponent it was spent against. A ballot maps each
    candidate on it to their votes in that race. A candidate
    who runs in several races (a primary and the general)
    collects each race's benefit."""
    benefit: dict[CandidateId, dict[CandidateId, int]] = defaultdict(dict)
    for stage, ballot in ballots:
        for target_id, against in _staged_amounts(udp_against, stage, ballot):
            strongest = _strongest_opponent(ballot, target_id)
            if strongest is not None:
                theirs = benefit[strongest]
                theirs[target_id] = theirs.get(target_id, 0) + against
    return benefit


def _staged_amounts(
    udp_against: dict[CandidateId, dict[Stage, int]],
    stage: Stage,
    ballot: Mapping[CandidateId, int],
) -> Iterable[tuple[CandidateId, int]]:
    for candidate_id in ballot:
        against = udp_against.get(candidate_id, {}).get(stage, 0)
        if against > 0:
            yield candidate_id, against


def _strongest_opponent(
    ballot: Mapping[CandidateId, int], target_id: CandidateId
) -> CandidateId | None:
    opponents = [cid for cid in ballot if cid != target_id]
    if not opponents:
        return None
    return max(opponents, key=lambda cid: (ballot[cid], cid.value))
