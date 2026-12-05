"""The committee-to-committee reader: file rows in,
committee transactions out.

This is the only place the file's raw strings exist. If the
FEC ever rearranges the file's columns, this is the only
file that changes.

The file holds millions of rows, so reading streams. The
money facts are the filing committee, the other party's
name, the kind, the amount, the date, the other committee's
ID when the filer names it, and the memo fields.
"""

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fec.committee import CommitteeId
from fec.committee_transaction import CommitteeTransaction
from fec.rows import iter_rows

COMMITTEE, KIND, NAME, DATE, AMOUNT, OTHER_ID = 0, 5, 7, 13, 14, 15
MEMO_CODE, MEMO_TEXT, SUB_ID = 18, 19, 20


def read_committee_transactions(path: Path) -> Iterator[CommitteeTransaction]:
    for fields in iter_rows(path):
        yield to_committee_transaction(fields)


def to_committee_transaction(fields: list[str]) -> CommitteeTransaction:
    return CommitteeTransaction(
        sub_id=int(fields[SUB_ID]),
        committee_id=CommitteeId(fields[COMMITTEE]),
        name=fields[NAME],
        transaction_type=fields[KIND],
        date=datetime.strptime(fields[DATE], "%m%d%Y").date() if fields[DATE] else None,
        amount_cents=int(Decimal(fields[AMOUNT]) * 100),
        other_id=CommitteeId(fields[OTHER_ID]) if fields[OTHER_ID] else None,
        memo_text=fields[MEMO_TEXT],
        memo_entry=fields[MEMO_CODE] == "X",
    )
