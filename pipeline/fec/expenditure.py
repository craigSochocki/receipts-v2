"""Independent expenditures: the itemized Schedule E record.

pas2 carries committee money in summary form. This is the
itemized file behind it: each row names the spender, the
candidate, the amount, and the election the spender filed the
spending under, which is what lets spending be attributed to
a primary or a general election instead of lumped together.
"""

from dataclasses import dataclass
from datetime import date

from fec.candidate import CandidateId
from fec.coded_enum import CodedEnum
from fec.committee import CommitteeId


class ElectionKind(CodedEnum):
    """The election a spender filed an expenditure under."""

    PRIMARY = ("P", "Primary")
    GENERAL = ("G", "General")
    SPECIAL = ("S", "Special")
    RUNOFF = ("R", "Runoff")
    CONVENTION = ("C", "Convention")
    OTHER = ("O", "Other")


class Stance(CodedEnum):
    """Whether an expenditure supports or opposes its candidate."""

    SUPPORT = ("S", "Supporting the candidate.")
    OPPOSE = ("O", "Opposing the candidate.")


@dataclass(frozen=True)
class Expenditure:
    spender_id: CommitteeId
    candidate_id: CandidateId | None
    election: ElectionKind
    stance: Stance | None
    amount_cents: int
    date: date | None  # the dissemination date, else the expenditure date
