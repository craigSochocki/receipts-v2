"""The committee master reader: file rows in, Committees out.

This is the only place the committee master's raw strings exist.
If the FEC ever rearranges the file's columns, this is the only
file that changes.
"""

from pathlib import Path

from fec.committee import Committee, CommitteeId, CommitteeType

ID, NAME, TYPE = 0, 1, 9


def read_committees(path: Path) -> list[Committee]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [to_committee(line.split("|")) for line in lines if line]


def to_committee(fields: list[str]) -> Committee:
    return Committee(
        id=CommitteeId(fields[ID]),
        name=fields[NAME],
        committee_type=CommitteeType.from_code(fields[TYPE]),
    )
