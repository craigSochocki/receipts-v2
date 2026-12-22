"""The general results reader: file rows in, Results out.

This is the only place the file's raw strings exist. The file
is a CSV with a header row, unlike the FEC's pipe-delimited
files, so it is read with the csv module, not fec.rows.

Only Senate and House rows become Results: the file also
carries state offices, which this project does not track.
Rows that share a race_id are one race: they share one Race.
"""

import csv
from collections.abc import Iterable, Mapping
from dataclasses import replace
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from fec.candidate import Office, Party, State
from results.calls import CALLS, Call
from results.race import Race
from results.result import Outcome, Result

OFFICES = {"Senate": Office.SENATE, "House": Office.HOUSE}

# The file codes party in one letter; the domain speaks the
# FEC's codes, so the letters translate here. A letter with no
# entry is a party this project has not met yet: UNKNOWN.
PARTIES = {
    "D": Party.DEMOCRATIC,
    "R": Party.REPUBLICAN,
    "I": Party.INDEPENDENT,
    "L": Party.LIBERTARIAN,
    "G": Party.GREEN,
    "O": Party.OTHER,
}


def read_results(path: Path) -> list[Result]:
    with path.open(encoding="utf-8", newline="") as file:
        return results_from_rows(csv.DictReader(file))


def results_from_rows(file_rows: Iterable[Mapping[str, str]]) -> list[Result]:
    """The file's rows, as the csv module or the pipeline reads them, to House and Senate Results."""
    rows = [row for row in file_rows if row["office"] in OFFICES]
    races: dict[str, Race] = {}
    results = []
    for row in rows:
        race_id = row["race_id"]
        if race_id not in races:
            races[race_id] = to_race(row)
        results.append(to_result(races[race_id], row))
    return apply_calls(results)


def apply_calls(results: list[Result]) -> list[Result]:
    """Layer the hand calls over the file's undecided races; a race the file decides keeps the file's word.

    A called race takes the file's own word for its status,
    "called": decided, not final. Its winner and losers take
    their outcomes, the recounted votes replace the filed ones,
    and the race's total and shares are recomputed from the
    votes it now carries.
    """
    called_races: dict[str, Race] = {}
    out = []
    for result in results:
        call = CALLS.get(result.race.race_id)
        if call is None or result.outcome is not Outcome.NOT_FINAL:
            out.append(result)
            continue
        if result.race.race_id not in called_races:
            called_races[result.race.race_id] = called_race(result.race, results, call)
        race = called_races[result.race.race_id]
        votes = call.votes.get(result.name, result.votes)
        out.append(replace(
            result,
            race=race,
            votes=votes,
            share_pct=share_of(votes, race.total_votes),
            outcome=Outcome.WON if result.name == call.winner else Outcome.LOST,
            reason="",
        ))
    return out


def called_race(race: Race, results: list[Result], call: Call) -> Race:
    total = sum(
        call.votes.get(result.name, result.votes or 0)
        for result in results
        if result.race.race_id == race.race_id
    )
    return replace(race, status="called", total_votes=total)


def share_of(votes: int | None, total: int | None) -> Decimal | None:
    if votes is None or not total:
        return None
    share = Decimal(votes) * 100 / Decimal(total)
    return share.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def to_race(row: Mapping[str, str]) -> Race:
    return Race(
        race_id=row["race_id"],
        state=State.from_code(row["state"]),
        office=OFFICES[row["office"]],
        district=district_of(row),
        title=row["title"],
        status=row["status"],
        total_votes=int(row["total_votes"]) if row["total_votes"] else None,
    )


def to_result(race: Race, row: Mapping[str, str]) -> Result:
    return Result(
        race=race,
        name=row["candidate"],
        party=PARTIES.get(row["party"], Party.UNKNOWN),
        votes=int(row["votes"]) if row["votes"] else None,
        share_pct=Decimal(row["share_pct"]) if row["share_pct"] else None,
        outcome=Outcome.from_code(row["outcome"]),
        reason=row["reason"],
    )


def district_of(row: Mapping[str, str]) -> str:
    # Race IDs name the seat: SEN-TX for a Senate race, MI-12 for
    # a House district, AK-AL for an at-large House seat. The FEC
    # files Senate seats and at-large districts as "00".
    if row["office"] == "Senate":
        return "00"
    token = row["race_id"].split("-", 1)[1]
    return "00" if token == "AL" else token.zfill(2)
