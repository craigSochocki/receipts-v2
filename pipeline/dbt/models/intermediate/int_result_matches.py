"""Each House and Senate result in Call the Map's file, with the FEC candidate it matches.

The matching is results.matcher, the same one exporters.results runs: Craig's approved
overrides first, then exact names, then scored names. A pair the matcher is unsure of,
or a ballot name with no filer sharing its surname, gets no candidate. Hand calls in
results/calls.py decide races the file still counts.
"""

from fec.candidate_reader import to_candidate
from results.match_overrides import MATCH_OVERRIDES
from results.matcher import match_results
from results.result import Outcome
from results.result_reader import results_from_rows

FILE_COLUMNS = (
    "race_id, state, office, title, status, outcome, reason, ballot_name as candidate, party,"
    " votes, share_pct, total_votes"
)
CANDIDATE_COLUMNS = "candidate_id, name, party, cast(election_year as varchar), office_state, office, district"
OUTCOMES = {Outcome.WON: "won", Outcome.LOST: "lost", Outcome.NOT_FINAL: "not_final"}


def model(dbt, session):
    # Rows go through plain Python: DuckDB's Python functions need numpy, which isn't installed.
    dbt.config(materialized="table")
    cycle = dbt.config.get("cycle")
    races = dbt.ref("stg_callthemap__races").project(FILE_COLUMNS)
    names = [column.split(" as ")[-1].strip() for column in FILE_COLUMNS.split(",")]
    # The csv module reads a blank field as "", DuckDB as null: the reader expects "".
    results = results_from_rows(
        {name: value or "" for name, value in zip(names, row)} for row in races.fetchall()
    )
    filers = (
        dbt.ref("stg_fec__candidates")
        .filter(f"cycle = {cycle} and election_year = {cycle} and office in ('H', 'S')")
        .project(CANDIDATE_COLUMNS)
    )
    candidates = [to_candidate([value or "" for value in row]) for row in filers.fetchall()]
    matching = match_results(results, candidates, MATCH_OVERRIDES)
    matched = {id(match.result): match for match in matching.matches}

    rows = []
    for result in results:
        match = matched.get(id(result))
        race = result.race
        rows.append((
            race.race_id,
            race.office.code,
            race.state.code,
            race.district,
            result.name,
            result.party.code,
            result.votes,
            None if result.share_pct is None else str(result.share_pct),
            OUTCOMES[result.outcome],
            race.status,
            result.reason,
            match.candidate.id.value if match else None,
            match.route if match else None,
        ))
    session.execute(
        "create or replace temp table result_matches ("
        " race_id varchar, chamber varchar, state varchar, district varchar, ballot_name varchar,"
        " party varchar, votes bigint, share_pct varchar, outcome varchar, status varchar, reason varchar,"
        " candidate_id varchar, match_route varchar)"
    )
    if rows:
        session.executemany("insert into result_matches values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    return session.table("result_matches")
