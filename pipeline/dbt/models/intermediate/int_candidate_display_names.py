"""The name as the site shows it, for each House candidate in FEC's candidate file.

display_name comes from fec.candidate, so the casing rules and Craig's override list
live in one place. dbt enforces contracts on SQL models only, so house_candidates
publishes this.
"""

from duckdb.sqltypes import VARCHAR

from fec.candidate import Candidate, CandidateId, Office, Party, State


def display_name(
    candidate_id: str, name: str, party: str, state: str, office: str, district: str, year: str
) -> str:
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
    dbt.config(materialized="table")
    session.create_function("display_name", display_name, [VARCHAR] * 7, VARCHAR)
    return (
        dbt.ref("stg_fec__candidates")
        .filter("office = 'H'")
        .project(
            """
        candidate_id,
        display_name(
            candidate_id, name, party, office_state, office, district, cast(election_year as varchar)
        ) as display_name
        """
        )
    )
