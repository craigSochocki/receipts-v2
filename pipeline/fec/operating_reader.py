"""The operating expenditures reader: file rows in,
expenditures out.

This is the only place the file's raw strings exist. If the
FEC ever rearranges the file's columns, this is the only
file that changes.

The file holds millions of rows, so reading streams. This
file writes its dates with slashes (01/31/2025) where the
other bulk files write MMDDYYYY; the slashes come off here.
The money facts are the spending committee, the payee, the
purpose and category, the amount, the date, and the memo
flag.
"""

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fec.committee import CommitteeId
from fec.operating import OperatingExpenditure
from fec.rows import iter_rows

COMMITTEE, NAME, DATE, AMOUNT, PURPOSE = 0, 8, 12, 13, 15
CATEGORY, CATEGORY_DESCRIPTION, MEMO_CODE, SUB_ID = 16, 17, 18, 21


def read_operating_expenditures(path: Path) -> Iterator[OperatingExpenditure]:
    for fields in iter_rows(path):
        yield to_operating_expenditure(fields)


def to_operating_expenditure(fields: list[str]) -> OperatingExpenditure:
    filed_date = fields[DATE].replace("/", "")
    return OperatingExpenditure(
        sub_id=int(fields[SUB_ID]),
        committee_id=CommitteeId(fields[COMMITTEE]),
        payee_name=fields[NAME],
        purpose=fields[PURPOSE],
        category=fields[CATEGORY],
        category_description=fields[CATEGORY_DESCRIPTION],
        date=datetime.strptime(filed_date, "%m%d%Y").date() if filed_date else None,
        amount_cents=int(Decimal(fields[AMOUNT]) * 100),
        memo_entry=fields[MEMO_CODE] == "X",
    )
