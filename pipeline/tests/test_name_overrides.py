import pytest

from fec.candidate import Candidate, CandidateId, Office, Party, State
from fec.name_overrides import DISPLAY_NAME_OVERRIDES


def candidate_with_id(candidate_id: str, name: str) -> Candidate:
    return Candidate(
        id=CandidateId(candidate_id),
        name=name,
        office=Office.SENATE,
        state=State.TEXAS,
        district="",
        party=Party.REPUBLICAN,
        election_year=2026,
    )


def test_every_key_is_a_candidate_id():
    for key in DISPLAY_NAME_OVERRIDES:
        assert CandidateId(key).value == key


def test_every_value_is_a_display_name():
    for value in DISPLAY_NAME_OVERRIDES.values():
        assert value and value == value.strip()
        assert not any(char.isdigit() for char in value)


@pytest.mark.parametrize("candidate_id, filed, shown", [
    ("S6TX00388", "PAXTON, WARREN KENNETH JR.", "Ken Paxton"),
    ("S6KY00286", "BARR, GARLAND ANDY", "Andy Barr"),
    ("H0IA01174", "ARENHOLZ, ASHLEY HINSON", "Ashley Hinson"),
])
def test_an_override_wins_over_the_rule(candidate_id, filed, shown):
    assert candidate_with_id(candidate_id, filed).display_name == shown


def test_an_unlisted_candidate_gets_the_rule():
    candidate = candidate_with_id("S6TX00388".replace("388", "389"), "PAXTON, WARREN KENNETH JR.")
    assert candidate.display_name == "Warren Kenneth Paxton Jr."
