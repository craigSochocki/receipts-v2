"""Individual contributions: one row per contribution a person
made to a committee, as the receiving committee reported it.

This is the itemized record behind the earmark questions: a
contribution routed through a conduit committee carries the
conduit in its memo text and the ultimate recipient in its
other ID. Amounts are exact integer cents and keep their
sign, so the file's rows sum as filed.
"""

from dataclasses import dataclass
from datetime import date

from fec.committee import CommitteeId


@dataclass(frozen=True)
class IndividualContribution:
    sub_id: int
    committee_id: CommitteeId  # the committee that received and reported it
    contributor_name: str
    city: str
    state: str
    zip_code: str
    employer: str
    occupation: str
    transaction_type: str  # as filed; the type vocabulary is not modeled yet
    date: date | None
    amount_cents: int
    other_id: CommitteeId | None  # the other committee named, when one is
    memo_text: str
    memo_entry: bool
