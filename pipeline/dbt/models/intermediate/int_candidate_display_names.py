"""The name as the site shows it, for each House and Senate candidate in FEC's candidate file.

display_name comes from fec.candidate, so the casing rules and Craig's override list
live in one place. dbt enforces contracts on SQL models only, so candidates
publishes this.
"""

from fec.candidate import Candidate, CandidateId, Office, Party, State


def display_name(candidate_id, name, party, state, office, district, year) -> str | None:
    if name is None:
        return None
    candidate = Candidate(
        id=CandidateId(candidate_id),
        name=name,
        office=Office.from_code(office),
        state=State.from_filing(state),
        district=district,
        party=Party.from_filing(party),
        election_year=int(year),
    )
    return candidate.display_name


def model(dbt, session):
    # Rows go through plain Python: DuckDB's Python functions need numpy, which isn't installed.
    dbt.config(materialized="table")
    candidates = (
        dbt.ref("stg_fec__candidates")
        .filter(f"cycle = {dbt.config.get('cycle')} and office in ('H', 'S')")
        .project("candidate_id, name, party, office_state, office, district, election_year")
    )
    names = [(row[0], display_name(*row)) for row in candidates.fetchall()]
    session.execute(
        "create or replace temp table candidate_display_names (candidate_id varchar, display_name varchar)"
    )
    if names:
        session.executemany("insert into candidate_display_names values (?, ?)", names)
    return session.table("candidate_display_names")
