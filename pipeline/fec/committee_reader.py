"""The committee master reader: file rows in, Committees out.

This is the only place the committee master's raw strings exist.
If the FEC ever rearranges the file's columns, this is the only
file that changes.
"""

from pathlib import Path

from fec.committee import Committee, CommitteeId, CommitteeType, OrganizationType
from fec.rows import read_rows

ID, NAME, TYPE, ORGANIZATION_TYPE = 0, 1, 9, 12


def read_committees(path: Path) -> list[Committee]:
    return [to_committee(fields) for fields in read_rows(path)]


def to_committee(fields: list[str]) -> Committee:
    return Committee(
        id=CommitteeId(fields[ID]),
        name=fields[NAME],
        committee_type=CommitteeType.from_code(fields[TYPE]),
        organization_type=OrganizationType.from_code(fields[ORGANIZATION_TYPE]),
    )
