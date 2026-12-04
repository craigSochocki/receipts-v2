from exporters.update_match_issue import build_body, checked_prefixes, proposal_prefix
from fec.candidate import Candidate, CandidateId, Office, Party, State
from results.matcher import Proposal
from results.race import Race
from results.result import Outcome, Result

RACE = Race("SEN-TX", State.TEXAS, Office.SENATE, "00", "Texas Senate", "final", None)


def proposal(ballot, filed, number, score=0.8):
    candidate = Candidate(
        CandidateId(f"S6TX{number:05d}"), filed, Office.SENATE, State.TEXAS, "00",
        Party.REPUBLICAN, 2026,
    )
    result = Result(RACE, ballot, Party.REPUBLICAN, 100, None, Outcome.LOST, "")
    return Proposal(result, candidate, score, None, "score below threshold")


def test_the_body_lists_each_proposal_as_a_checkbox():
    staged = [proposal("Tom Cotton", "COTTON, THOMAS", 1)]
    body = build_body(staged, set())
    assert "**1 staged.**" in body
    assert "- [ ] Tom Cotton → Thomas Cotton (S6TX00001, Texas Senate)" in body
    assert "score below threshold" in body


def test_checked_boxes_carry_forward():
    staged = [
        proposal("Tom Cotton", "COTTON, THOMAS", 1),
        proposal("Josh Turek", "TUREK, JOSHUA", 2),
    ]
    body = build_body(staged, set())
    decided = body.replace("- [ ] Tom Cotton", "- [x] Tom Cotton")
    carried = build_body(staged, checked_prefixes(decided))
    assert "- [x] Tom Cotton" in carried
    assert "- [ ] Josh Turek" in carried
    assert checked_prefixes(carried) == {proposal_prefix(staged[0])}


def test_the_body_stays_under_the_apis_limit():
    staged = [proposal(f"Ballot Name {n} Of A Rather Long District", f"NAME {n}, FILED", n)
              for n in range(1, 601)]
    body = build_body(staged, set())
    assert len(body) < 65_536
    assert "more, in the match report" in body
