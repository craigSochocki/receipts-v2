"""The primary results reader: county rows in, Results out.

The primary files are OpenElections county files: one row
per candidate per county, so the reader aggregates them
into candidate totals. This is the only place the file's
raw strings exist.

A primary race is one party's contest for one seat, and its
winner is the candidate with the most votes: the file names
no winner. Only Senate and House races become Results. The
file publishes no shares, so a Result's share is None; the
votes themselves are all here.
"""

import csv
from pathlib import Path

from fec.candidate import Office, Party, State
from fec.labels import label
from results.race import Race, Stage
from results.result import Outcome, Result

OFFICES = {"U.S. Senate": Office.SENATE, "U.S. House": Office.HOUSE}


def ordinal(district: str) -> str:
    number = int(district)
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def read_primary_results(path: Path, state: State) -> list[Result]:
    with path.open(encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["office"] in OFFICES]
    totals: dict[tuple[Office, str, Party, str], int] = {}
    for row in rows:
        office = OFFICES[row["office"]]
        district = "00" if office is Office.SENATE else row["district"].zfill(2)
        key = (office, district, Party.from_code(row["party"]), row["candidate"])
        totals[key] = totals.get(key, 0) + int(row["votes"])

    by_race: dict[tuple[Office, str, Party], list[tuple[str, int]]] = {}
    for (office, district, party, name), votes in totals.items():
        by_race.setdefault((office, district, party), []).append((name, votes))

    results = []
    for (office, district, party), candidates in by_race.items():
        race = to_race(state, office, district, party, sum(v for _, v in candidates))
        winning = max(v for _, v in candidates)
        for name, votes in candidates:
            outcome = Outcome.WON if votes == winning else Outcome.LOST
            results.append(Result(race, name, party, votes, None, outcome, ""))
    return sorted(results, key=lambda r: (r.race.race_id, -(r.votes or 0), r.name))


def to_race(state: State, office: Office, district: str, party: Party, total_votes: int) -> Race:
    if office is Office.SENATE:
        race_id = f"SEN-{state.code}-{party.code}"
        title = f"{label(state)} Senate, {label(party)} primary"
    else:
        race_id = f"{state.code}-{district}-{party.code}"
        title = f"{label(state)} {ordinal(district)} District, {label(party)} primary"
    return Race(
        race_id=race_id,
        state=state,
        office=office,
        district=district,
        title=title,
        status="",
        total_votes=total_votes,
        stage=Stage.PRIMARY,
        party=party,
    )
