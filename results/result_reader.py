"""The general results reader: file rows in, Results out.

This is the only place the file's raw strings exist. The file
is a CSV with a header row, unlike the FEC's pipe-delimited
files, so it is read with the csv module, not fec.rows.

Only Senate and House rows become Results: the file also
carries state offices, which this project does not track.
"""

import csv
from pathlib import Path

from fec.candidate import Office, Party, State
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
    return [to_result(row) for row in rows]


def to_result(row: dict[str, str]) -> Result:
    return Result(
        state=State.from_code(row["state"]),
        office=OFFICES[row["office"]],
        district=district_of(row),
        name=row["candidate"],
        party=PARTIES.get(row["party"], Party.UNKNOWN),
        votes=int(row["votes"]) if row["votes"] else None,
        outcome=Outcome.from_code(row["outcome"]),
        reason=row["reason"],
        status=row["status"],
    )


def district_of(row: dict[str, str]) -> str:
    # Race IDs name the seat: SEN-TX for a Senate race, MI-12 for
    # a House district, AK-AL for an at-large House seat. The FEC
    # files Senate seats and at-large districts as "00".
    if row["office"] == "Senate":
        return "00"
    token = row["race_id"].rsplit("-", 1)[1]
    return "00" if token == "AL" else token.zfill(2)
