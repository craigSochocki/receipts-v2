"""Committee-to-committee transactions: contributions and
transfers between registered committees, as the giving
committee reported them.

One row is one transaction by the filing committee: a
contribution to another committee, a transfer from an
affiliated committee or a joint fundraising committee, and
the rest of the committee-to-committee vocabulary. Amounts
are exact integer cents and keep their sign.
"""

from dataclasses import dataclass
from datetime import date

from fec.committee import CommitteeId


@dataclass(frozen=True)
class CommitteeTransaction:
    sub_id: int
    committee_id: CommitteeId  # the committee that filed the transaction
    name: str  # the other party's name, as filed
    transaction_type: str  # as filed; the type vocabulary is not modeled yet
    date: date | None
    amount_cents: int
    other_id: CommitteeId | None  # the other committee, when its ID is filed
    memo_text: str
    memo_entry: bool
