"""The candidate master reader: file rows in, Candidates out.

This is the only place the candidate master's raw strings exist.
If the FEC ever rearranges the file's columns, this is the only
file that changes.
"""

from pathlib import Path

from fec.candidate import Candidate, CandidateId, Office

ID, NAME, PARTY, ELECTION_YEAR, STATE, OFFICE, DISTRICT = 0, 1, 2, 3, 4, 5, 6


def read_candidates(path: Path) -> list[Candidate]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [to_candidate(line.split("|")) for line in lines if line]


def to_candidate(fields: list[str]) -> Candidate:
    return Candidate(
        id=CandidateId(fields[ID]),
        name=fields[NAME],
        office=Office.from_code(fields[OFFICE]),
        state=fields[STATE],
        district=fields[DISTRICT],
        party=fields[PARTY],
        election_year=int(fields[ELECTION_YEAR]),
    )
