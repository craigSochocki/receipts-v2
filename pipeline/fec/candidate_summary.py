"""Candidate summaries: what a candidate's own campaign reports.

The candidate master says who is running; this file (webl for
House and Senate candidates, weball for all federal candidates)
carries the totals from the campaign's own reports: receipts,
disbursements, cash on hand, and debts. These are the figures
fec.gov leads with on a candidate's page, a different pot from
the committee money in pas2.
"""

from dataclasses import dataclass

from fec.candidate import CandidateId, Party


@dataclass(frozen=True)
class CandidateSummary:
    candidate_id: CandidateId
    name: str  # as filed
    party: Party
    receipts_cents: int
    disbursements_cents: int
    cash_on_hand_cents: int
    debts_cents: int
