"""Electioneering communications: broadcast ads that name a
candidate in the weeks before an election, filed by the groups
that air them.

An electioneering communication is not an independent
expenditure: it need not advocate for or against the
candidate, only refer to them. Each row names the spender,
the candidate, and the share of the disbursement attributed
to that candidate when one communication names several.
"""

from dataclasses import dataclass
from datetime import date

from fec.candidate import CandidateId
from fec.committee import CommitteeId


@dataclass(frozen=True)
class ElectioneeringCommunication:
    committee_id: CommitteeId
    candidate_id: CandidateId | None
    share_cents: int  # the part of the disbursement attributed to this candidate
    date: date | None  # the communication date
