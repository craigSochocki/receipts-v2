from decimal import Decimal
from pathlib import Path

from fec.candidate import Office, Party, State
from results.result import Outcome
from results.result_reader import read_results, to_race, to_result


def row(**values: str) -> dict[str, str]:
    base = {
        "race_id": "SEN-TX",
        "state": "TX",
        "office": "Senate",
        "title": "Texas Senate",
        "candidate": "James Talarico",
        "party": "D",
        "votes": "5461440",
        "share_pct": "55.05",
        "total_votes": "9920408",
        "outcome": "won",
        "reason": "",
        "status": "called",
    }
    return {**base, **values}


def result_for(**values: str):
    data = row(**values)
    return to_result(to_race(data), data)


def test_senate_result_takes_the_win_and_files_district_as_zeroes():
    result = result_for()
    assert result.race.state is State.TEXAS
    assert result.race.office is Office.SENATE
    assert result.race.district == "00"
    assert result.race.seat == "Senate"
    assert result.race.title == "Texas Senate"
    assert result.party is Party.DEMOCRATIC
    assert result.votes == 5461440
    assert result.share_pct == Decimal("55.05")
    assert result.race.total_votes == 9920408
    assert result.outcome is Outcome.WON
    assert result.won is True


def test_house_result_takes_its_district_from_the_race_id():
    result = result_for(race_id="MI-12", state="MI", office="House", outcome="")
    assert result.race.office is Office.HOUSE
    assert result.race.district == "12"
    assert result.race.seat == "House 12"
    assert result.outcome is Outcome.LOST
    assert result.won is False


def test_an_undecided_race_is_not_final_and_keeps_its_reason():
    result = result_for(outcome="not_final", reason="runoff December 12", status="counting")
    assert result.outcome is Outcome.NOT_FINAL
    assert result.reason == "runoff December 12"
    assert result.race.status == "counting"
    assert result.won is False


def test_at_large_house_seat_files_as_zeroes():
    result = result_for(race_id="AK-AL", state="AK", office="House")
    assert result.race.district == "00"
    assert result.race.seat == "House 00"


def test_a_called_race_can_have_no_published_count():
    result = result_for(votes="", share_pct="", total_votes="")
    assert result.votes is None
    assert result.share_pct is None
    assert result.race.total_votes is None
    assert result.won is True


def test_read_results_keeps_only_federal_races(tmp_path: Path):
    path = tmp_path / "races.csv"
    path.write_text(
        "race_id,state,office,title,candidate,party,votes,share_pct,total_votes,outcome,reason,status\n"
        "SEN-TX,TX,Senate,Texas Senate,James Talarico,D,5461440,55.05,9920408,won,,called\n"
        "GOV-TX,TX,Governor,Texas Governor,Jane Doe,D,100,,,,,final\n",
        encoding="utf-8",
    )
    results = read_results(path)
    assert [result.name for result in results] == ["James Talarico"]


def test_read_results_shares_one_race_across_its_rows(tmp_path: Path):
    path = tmp_path / "races.csv"
    path.write_text(
        "race_id,state,office,title,candidate,party,votes,share_pct,total_votes,outcome,reason,status\n"
        "SEN-TX,TX,Senate,Texas Senate,James Talarico,D,5461440,55.05,9920408,won,,called\n"
        "SEN-TX,TX,Senate,Texas Senate,Ken Paxton,R,4257012,42.92,9920408,,called\n",
        encoding="utf-8",
    )
    results = read_results(path)
    assert len(results) == 2
    assert results[0].race is results[1].race


def test_apply_calls_marks_the_called_race() -> None:
    from results.calls import CALLS
    from results.result_reader import apply_calls

    assert "MN-01" in CALLS  # the call this test exercises
    undecided = [
        result_for(race_id="MN-01", title="Minnesota 1st District",
                   office="House", state="MN", candidate="Jake Johnson",
                   party="D", votes="163065", share_pct="49.99",
                   total_votes="326197", outcome="not_final",
                   reason="recount, to be certified December 8",
                   status="counting"),
        result_for(race_id="MN-01", title="Minnesota 1st District",
                   office="House", state="MN", candidate="Brad Finstad",
                   party="R", votes="162741", share_pct="49.89",
                   total_votes="326197", outcome="not_final",
                   reason="recount, to be certified December 8",
                   status="counting"),
    ]
    called = apply_calls(undecided)
    johnson, finstad = called
    assert johnson.outcome is Outcome.WON
    assert johnson.votes == 163_154
    assert finstad.outcome is Outcome.LOST
    assert finstad.votes == 162_837
    assert johnson.race.status == "called"
    assert johnson.race.total_votes == 163_154 + 162_837
    assert johnson.share_pct == Decimal("50.05")
    assert finstad.share_pct == Decimal("49.95")
    assert johnson.reason == ""


def test_a_hand_call_gives_way_once_the_file_decides_the_race() -> None:
    from results.result_reader import apply_calls

    decided = [
        result_for(race_id="MN-01", title="Minnesota 1st District",
                   office="House", state="MN", candidate="Jake Johnson",
                   party="D", votes="163200", share_pct="50.01",
                   total_votes="326400", outcome="won", status="final"),
    ]
    assert apply_calls(decided) == decided


def test_apply_calls_leaves_other_races_alone() -> None:
    from results.result_reader import apply_calls

    results = [result_for()]
    assert apply_calls(results) == results
