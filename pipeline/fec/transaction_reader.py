"""The pas2 reader: file rows in, Transactions out.

This is the only place pas2's raw strings exist. If the FEC
ever rearranges the file's columns, this is the only file
that changes.

Most of the file's 22 columns are not read: payee names and
addresses, report and image numbers, and the filer's own
transaction ID are filing details, not money facts. The money
facts are the committee, the candidate, the kind, the amount,
the date, and the memo fields.
"""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.rows import read_rows
from fec.transaction import Transaction, TransactionKind

COMMITTEE, KIND, DATE, AMOUNT, CANDIDATE, MEMO_CODE, MEMO_TEXT, SUB_ID = 0, 5, 13, 14, 16, 19, 20, 21


def read_transactions(path: Path) -> list[Transaction]:
    return [to_transaction(fields) for fields in read_rows(path)]


def to_transaction(fields: list[str]) -> Transaction:
    return Transaction(
        sub_id=int(fields[SUB_ID]),
        committee_id=CommitteeId(fields[COMMITTEE]),
        candidate_id=CandidateId(fields[CANDIDATE]) if fields[CANDIDATE] else None,
        kind=TransactionKind.from_code(fields[KIND]),
        amount_cents=int(Decimal(fields[AMOUNT]) * 100),
        date=datetime.strptime(fields[DATE], "%m%d%Y").date() if fields[DATE] else None,
        memo_text=fields[MEMO_TEXT],
        memo_entry=fields[MEMO_CODE] == "X",
    )
