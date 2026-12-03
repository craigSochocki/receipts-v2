"""Transactions: committee money for and against candidates.

One Transaction is one row of pas2, the FEC's file of committee
transactions tied to candidates. It holds IDs, not objects, for
the same reason Linkage does: some IDs in the file resolve to
no candidate or committee in this cycle's masters.

Amounts are exact integer cents and keep their sign: a refund
is a negative transaction, and the file's rows sum as filed.
"""

from dataclasses import dataclass
from datetime import date
from enum import Enum

from fec.candidate import CandidateId
from fec.committee import CommitteeId


class TransactionKind(Enum):
    """The FEC's pas2 transaction types."""

    CONTRIBUTION = ("24K", "A contribution made to a candidate's committee.")
    INDEPENDENT_EXPENDITURE_FOR = ("24E", "An independent expenditure supporting a candidate.")
    INDEPENDENT_EXPENDITURE_AGAINST = ("24A", "An independent expenditure opposing a candidate.")
    COORDINATED_PARTY_EXPENDITURE = ("24C", "A coordinated party expenditure: spent by a party committee in coordination with a candidate.")
    IN_KIND_CONTRIBUTION = ("24Z", "An in-kind contribution made to a registered filer.")
    COMMUNICATION_COST_FOR = ("24F", "A communication cost for a candidate, reported by a Form 7 filer.")
    COMMUNICATION_COST_AGAINST = ("24N", "A communication cost against a candidate, reported by a Form 7 filer.")

    def __init__(self, code: str, description: str) -> None:
        self.code = code
        self.description = description

    @classmethod
    def from_code(cls, code: str) -> "TransactionKind":
        for member in cls:
            if member.code == code:
                return member
        raise ValueError(f"Unknown transaction type code: {code!r}")


@dataclass(frozen=True)
class Transaction:
    sub_id: int
    committee_id: CommitteeId
    candidate_id: CandidateId | None
    kind: TransactionKind
    amount_cents: int
    date: date | None
    memo_text: str
    memo_entry: bool

    def is_earmarked(self) -> bool:
        return "earmark" in self.memo_text.lower()

    def is_independent_expenditure(self) -> bool:
        return self.kind in (
            TransactionKind.INDEPENDENT_EXPENDITURE_FOR,
            TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST,
        )
