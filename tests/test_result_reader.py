from pathlib import Path

from fec.candidate import Office, Party, State
from results.result import Outcome
from results.result_reader import read_results, to_result


def row(**values: str) -> dict[str, str]:
    base = {
        "race_id": "SEN-TX",
        "state": "TX",
        "office": "Senate",
        "candidate": "James Talarico",
        "party": "D",
        "votes": "5461440",
        "outcome": "won",
        "reason": "",
        "status": "called",
    }
    return {**base, **values}


def test_senate_result_takes_the_win_and_files_district_as_zeroes():
    result = to_result(row())
    assert result.state is State.TEXAS
    assert result.office is Office.SENATE
    assert result.party is Party.DEMOCRATIC
    assert result.district == "00"
    assert result.votes == 5461440
    assert result.outcome is Outcome.WON
    assert result.won is True


def test_house_result_takes_its_district_from_the_race_id():
    result = to_result(row(race_id="MI-12", state="MI", office="House", outcome=""))
    assert result.office is Office.HOUSE
    assert result.district == "12"
    assert result.outcome is Outcome.LOST
    assert result.won is False


def test_an_undecided_race_is_not_final_and_keeps_its_reason():
    result = to_result(
        row(outcome="not_final", reason="runoff December 12", status="counting")
    )
    assert result.outcome is Outcome.NOT_FINAL
    assert result.reason == "runoff December 12"
    assert result.won is False


def test_at_large_house_seat_files_as_zeroes():
    result = to_result(row(race_id="AK-AL", state="AK", office="House"))
    assert result.district == "00"


def test_a_called_race_can_have_no_published_count():
    result = to_result(row(votes=""))
    assert result.votes is None
    assert result.won is True


def test_read_results_keeps_only_federal_races(tmp_path: Path):
    path = tmp_path / "races.csv"
    path.write_text(
        "race_id,state,office,candidate,party,votes,outcome,reason,status\n"
        "SEN-TX,TX,Senate,James Talarico,D,5461440,won,,called\n"
        "GOV-TX,TX,Governor,Jane Doe,D,100,,,final\n",
        encoding="utf-8",
    )
    results = read_results(path)
    assert [result.name for result in results] == ["James Talarico"]
