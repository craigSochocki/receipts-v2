"""The candidate master reader: file rows in, Candidates out.

This is the only place the candidate master's raw strings exist.
If the FEC ever rearranges the file's columns, this is the only
file that changes.
"""

from pathlib import Path

from fec.candidate import Candidate, CandidateId, Office, Party, State
from fec.rows import read_rows

ID, NAME, PARTY, ELECTION_YEAR, STATE, OFFICE, DISTRICT = 0, 1, 2, 3, 4, 5, 6


def read_candidates(path: Path) -> list[Candidate]:
    return [to_candidate(fields) for fields in read_rows(path)]


def to_candidate(fields: list[str]) -> Candidate:
    return Candidate(
        id=CandidateId(fields[ID]),
        name=fields[NAME],
        office=Office.from_code(fields[OFFICE]),
        state=State.from_filing(fields[STATE]),
        district=fields[DISTRICT],
        party=Party.from_filing(fields[PARTY]),
        election_year=int(fields[ELECTION_YEAR]),
    )
