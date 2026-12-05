"""The electioneering communications reader: CSV rows in,
communications out.

The FEC publishes this file as a headed CSV. This is the only
place its raw strings exist.
"""

import csv
from decimal import Decimal
from pathlib import Path

from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.electioneering import ElectioneeringCommunication
from fec.expenditure_reader import parse_date


def read_communications(path: Path) -> list[ElectioneeringCommunication]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [to_communication(row) for row in csv.DictReader(handle)]


def to_communication(row: dict[str, str]) -> ElectioneeringCommunication:
    return ElectioneeringCommunication(
        committee_id=CommitteeId(row["COMMITTEE_ID"].upper()),
        candidate_id=CandidateId(row["CANDIDATE_ID"].upper()) if row["CANDIDATE_ID"] else None,
        share_cents=int(Decimal(row["CALCULATED_CANDIDATE_SHARE"]) * 100),
        date=parse_date(row["COMMUNICATION_DATE"]),
    )
