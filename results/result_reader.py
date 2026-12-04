"""The general results reader: file rows in, Results out.

This is the only place the file's raw strings exist. The file
is a CSV with a header row, unlike the FEC's pipe-delimited
files, so it is read with the csv module, not fec.rows.

Only Senate and House rows become Results: the file also
carries state offices, which this project does not track.
Rows that share a race_id are one race: they share one Race.
"""

import csv
from decimal import Decimal
from pathlib import Path

from fec.candidate import Office, Party, State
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
        rows = [row for row in csv.DictReader(file) if row["office"] in OFFICES]
    races: dict[str, Race] = {}
    results = []
    for row in rows:
        race_id = row["race_id"]
        if race_id not in races:
            races[race_id] = to_race(row)
        results.append(to_result(races[race_id], row))
    return results


def to_race(row: dict[str, str]) -> Race:
    return Race(
        race_id=row["race_id"],
        state=State.from_code(row["state"]),
        office=OFFICES[row["office"]],
        district=district_of(row),
        title=row["title"],
        status=row["status"],
        total_votes=int(row["total_votes"]) if row["total_votes"] else None,
    )


def to_result(race: Race, row: dict[str, str]) -> Result:
    return Result(
        race=race,
        name=row["candidate"],
        party=PARTIES.get(row["party"], Party.UNKNOWN),
        votes=int(row["votes"]) if row["votes"] else None,
        share_pct=Decimal(row["share_pct"]) if row["share_pct"] else None,
        outcome=Outcome.from_code(row["outcome"]),
        reason=row["reason"],
    )


def district_of(row: dict[str, str]) -> str:
    # Race IDs name the seat: SEN-TX for a Senate race, MI-12 for
    # a House district, AK-AL for an at-large House seat. The FEC
    # files Senate seats and at-large districts as "00".
    if row["office"] == "Senate":
        return "00"
    token = row["race_id"].split("-", 1)[1]
    return "00" if token == "AL" else token.zfill(2)
