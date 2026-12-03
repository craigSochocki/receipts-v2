"""The candidate-committee linkage reader: file rows in, Linkages out.

This is the only place the linkage file's raw strings exist.
If the FEC ever rearranges the file's columns, this is the only
file that changes.

Two of the file's columns are not read. The FEC election year is
2026 on every row by construction (it is the pin's cycle), and
the committee type is the committee's own fact, owned by the
committee master.
"""

from pathlib import Path

from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.linkage import Designation, Linkage

CANDIDATE, ELECTION_YEAR, COMMITTEE, DESIGNATION, LINKAGE_ID = 0, 1, 3, 5, 6


def read_linkages(path: Path) -> list[Linkage]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [to_linkage(line.split("|")) for line in lines if line]


def to_linkage(fields: list[str]) -> Linkage:
    return Linkage(
        candidate_id=to_candidate_id(fields[CANDIDATE]),
        committee_id=CommitteeId(fields[COMMITTEE]),
        designation=Designation.from_code(fields[DESIGNATION]),
        election_year=int(fields[ELECTION_YEAR]),
        linkage_id=int(fields[LINKAGE_ID]),
    )


def to_candidate_id(raw: str) -> CandidateId | None:
    if raw.startswith("C"):
        return None
    return CandidateId(raw)
