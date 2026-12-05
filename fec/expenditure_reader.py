"""The independent expenditure reader: CSV rows in, Expenditures out.

The FEC publishes this file as a headed CSV, unlike the pipe
files the other readers take. This is the only place its raw
strings exist. A few rows carry their IDs in lowercase; the
IDs are canonical uppercase, so they are folded here.
"""

import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.expenditure import ElectionKind, Expenditure, Stance


def read_expenditures(path: Path) -> list[Expenditure]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [to_expenditure(row) for row in csv.DictReader(handle)]


def to_expenditure(row: dict[str, str]) -> Expenditure:
    return Expenditure(
        spender_id=CommitteeId(row["spe_id"].upper()),
        candidate_id=CandidateId(row["cand_id"].upper()) if row["cand_id"] else None,
        election=ElectionKind.from_code(row["ele_type"]),
        stance=Stance.from_code(row["sup_opp"]) if row["sup_opp"] else None,
        amount_cents=int(Decimal(row["exp_amo"]) * 100),
        date=parse_date(row["dissem_dt"] or row["exp_date"]),
    )


def parse_date(raw: str) -> date | None:
    # The file writes its dates as 02-JUL-26.
    return datetime.strptime(raw, "%d-%b-%y").date() if raw else None
