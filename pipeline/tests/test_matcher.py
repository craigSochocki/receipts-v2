import pytest

from fec.candidate import Candidate, CandidateId, Office, Party, State
from results.matcher import match_results
from results.race import Race
from results.result import Outcome, Result

SENATE = Race("SEN-TX", State.TEXAS, Office.SENATE, "00", "Texas Senate", "final", None)


def candidate(name, party=Party.REPUBLICAN, number=1, office=Office.SENATE, district="00"):
    letter = "S" if office is Office.SENATE else "H"
    return Candidate(
        CandidateId(f"{letter}6TX{number:05d}"), name, office, State.TEXAS, district, party, 2026
    )


def result(name, party=Party.REPUBLICAN, race=SENATE):
    return Result(race, name, party, 100, None, Outcome.LOST, "")


def test_an_exact_match_on_the_filed_name():
    matching = match_results([result("John Tester")], [candidate("TESTER, JOHN")])
    assert [(m.candidate.name, m.route) for m in matching.matches] == [("TESTER, JOHN", "exact")]


def test_an_accented_ballot_name_matches_its_unaccented_filing():
    matching = match_results(
        [result("Nanette Barragán"), result("Ben Ray Luján")],
        [candidate("BARRAGAN, NANETTE"), candidate("LUJAN, BEN RAY", number=2)],
    )
    assert sorted(m.candidate.name for m in matching.matches) == ["BARRAGAN, NANETTE", "LUJAN, BEN RAY"]


def test_an_override_wins_over_everything():
    overrides = {("SEN-TX", "Tom Cotton"): "S6TX00001"}
    matching = match_results(
        [result("Tom Cotton")], [candidate("COTTON, THOMAS")], overrides
    )
    assert [m.route for m in matching.matches] == ["override"]


def test_a_scored_match():
    matching = match_results([result("Jon Tester")], [candidate("TESTER, JOHN")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == pytest.approx(6 / 7)


def test_a_diminutive_matches():
    matching = match_results([result("Tom Cotton")], [candidate("COTTON, THOMAS")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == 1.0


def test_a_subset_of_given_names_matches():
    rows = [result("Robert Wilson")]
    matching = match_results(rows, [candidate("WILSON, JAMES ROBERT")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == 1.0


def test_the_floor_matches_a_clear_winner():
    matching = match_results([result("Will Wilson")], [candidate("WILSON, WILLIAM")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == pytest.approx(8 / 11)


def test_the_floor_needs_daylight():
    rows = [result("Will Wilson")]
    pool = [candidate("WILSON, WILLIAM", number=1), candidate("WILSON, WILLIE", number=2)]
    matching = match_results(rows, pool)
    assert matching.matches == []
    assert [p.reason for p in matching.staged] == ["runner-up too close"]


def test_a_party_disagreement_is_staged():
    rows = [result("John Tester", party=Party.DEMOCRATIC)]
    matching = match_results(rows, [candidate("TESTER, JOHN")])
    assert matching.matches == []
    assert [p.reason for p in matching.staged] == ["party disagreement"]


def test_democratic_and_democratic_farmer_labor_agree():
    rows = [result("John Tester", party=Party.DEMOCRATIC)]
    pool = [candidate("TESTER, JOHN", party=Party.DEMOCRATIC_FARMER_LABOR)]
    matching = match_results(rows, pool)
    assert len(matching.matches) == 1


def test_a_close_runner_up_is_staged():
    rows = [result("Jame Wilson")]
    pool = [candidate("WILSON, JAMES", number=1), candidate("WILSON, JAMIE", number=2)]
    matching = match_results(rows, pool)
    assert matching.matches == []
    assert [p.reason for p in matching.staged] == ["runner-up too close"]


def test_the_surname_gates():
    matching = match_results([result("James Talerico")], [candidate("TALARICO, JAMES")])
    assert matching.matches == []
    assert matching.staged == []
    assert len(matching.unmatched) == 1


def test_one_candidate_serves_one_ballot_row():
    rows = [result("Jon Tester"), result("John Tester")]
    matching = match_results(rows, [candidate("TESTER, JOHN")])
    assert [m.result.name for m in matching.matches] == ["John Tester"]
    assert [p.reason for p in matching.staged] == [
        "the best candidate was claimed by another ballot row"
    ]


def test_a_write_in_is_unmatched():
    matching = match_results([result("Write-In")], [candidate("TESTER, JOHN")])
    assert len(matching.unmatched) == 1


def test_the_ballots_nickname_form_scores():
    rows = [result('James "Jim" McDermott')]
    matching = match_results(rows, [candidate("MCDERMOTT, JIM")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == 1.0


def test_a_blank_senate_district_still_pools():
    blank = candidate("TESTER, JOHN", district="")
    matching = match_results([result("John Tester")], [blank])
    assert len(matching.matches) == 1


def test_other_never_disagrees():
    rows = [result("John Tester", party=Party.OTHER)]
    matching = match_results(rows, [candidate("TESTER, JOHN", party=Party.DEMOCRATIC)])
    assert len(matching.matches) == 1
    rows = [result("John Tester", party=Party.INDEPENDENT)]
    matching = match_results(rows, [candidate("TESTER, JOHN", party=Party.OTHER)])
    assert len(matching.matches) == 1


def test_a_curly_quoted_nickname_scores():
    rows = [result("Abraham \u201cAbe\u201d Hamadeh")]
    matching = match_results(rows, [candidate("HAMADEH, ABRAHAM")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == 1.0


def test_a_middle_name_on_the_filing_scores():
    matching = match_results([result("Virginia Foxx")], [candidate("FOXX, VIRGINIA ANN")])
    assert [m.route for m in matching.matches] == ["scored"]
    assert matching.matches[0].score == 1.0


def test_the_pool_is_the_seat():
    house = candidate("TESTER, JOHN", office=Office.HOUSE, district="01")
    matching = match_results([result("John Tester")], [house])
    assert matching.matches == []
    assert len(matching.unmatched) == 1
