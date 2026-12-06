"""The individual contributions reader: file rows in,
contributions out.

This is the only place the file's raw strings exist. If the
FEC ever rearranges the file's columns, this is the only
file that changes.

The file holds tens of millions of rows, so reading streams:
the reader yields contributions one at a time and never
holds the file in memory. Most of the file's 21 columns are
read; the report, image, and transaction IDs are filing
details, not money facts.
"""

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fec.committee import CommitteeId
from fec.individual import IndividualContribution
from fec.rows import iter_rows

COMMITTEE, NAME, CITY, STATE, ZIP_CODE, EMPLOYER, OCCUPATION = 0, 7, 8, 9, 10, 11, 12
KIND, DATE, AMOUNT, OTHER_ID, MEMO_CODE, MEMO_TEXT, SUB_ID = 5, 13, 14, 15, 18, 19, 20


def read_contributions(path: Path) -> Iterator[IndividualContribution]:
    for fields in iter_rows(path):
        yield to_contribution(fields)


def to_contribution(fields: list[str]) -> IndividualContribution:
    return IndividualContribution(
        sub_id=int(fields[SUB_ID]),
        committee_id=CommitteeId(fields[COMMITTEE]),
        contributor_name=fields[NAME],
        city=fields[CITY],
        state=fields[STATE],
        zip_code=fields[ZIP_CODE],
        employer=fields[EMPLOYER],
        occupation=fields[OCCUPATION],
        transaction_type=fields[KIND],
        date=datetime.strptime(fields[DATE], "%m%d%Y").date() if fields[DATE] else None,
        amount_cents=int(Decimal(fields[AMOUNT]) * 100),
        other_id=CommitteeId(fields[OTHER_ID]) if fields[OTHER_ID] else None,
        memo_text=fields[MEMO_TEXT],
        memo_entry=fields[MEMO_CODE] == "X",
    )
