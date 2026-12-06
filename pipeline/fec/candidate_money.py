"""Money around a candidate, totaled from committee transactions.

The rules here are decisions Craig set on Dec 3, 2026, stated
once, here. AIPAC's figure is its own contributions, net as
filed, plus earmarks transmitted through AIPAC to the
candidate; rows voiding an earmark are refunds to the donor,
never receipts, and never subtract. The UDP figures are the
United Democracy Project's independent spending for and against
the candidate; spending against an opponent is credited to no
one, because the filings cannot say whom it was meant to help.
The corporate PAC figure is contributions and in-kind
contributions from corporate PACs, net as filed;
Committee.is_corporate_pac says which committees those are.

Contributions, independent spending for, and independent
spending against are different acts. They are totaled in
separate fields and never added together, except in
total_cents, which exists only as a sort key.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from fec.candidate import CandidateId
from fec.committee import Committee, CommitteeId
from fec.seeds import named_committee_id
from fec.transaction import Transaction, TransactionKind

AIPAC = CommitteeId(named_committee_id("aipac"))
UDP = CommitteeId(named_committee_id("udp"))

CONTRIBUTION_KINDS = (TransactionKind.CONTRIBUTION, TransactionKind.IN_KIND_CONTRIBUTION)


@dataclass
class CandidateMoney:
    """One candidate's committee money, totaled by kind."""

    contributions_cents: int = 0
    ie_for_cents: int = 0
    ie_against_cents: int = 0
    aipac_own_cents: int = 0
    aipac_earmarked_cents: int = 0
    udp_for_cents: int = 0
    udp_against_cents: int = 0

    def add(self, transaction: Transaction) -> None:
        kind = transaction.kind
        if kind in CONTRIBUTION_KINDS:
            self.contributions_cents += transaction.amount_cents
        elif kind is TransactionKind.INDEPENDENT_EXPENDITURE_FOR:
            self.ie_for_cents += transaction.amount_cents
        elif kind is TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST:
            self.ie_against_cents += transaction.amount_cents
        if transaction.committee_id == AIPAC and kind is TransactionKind.CONTRIBUTION:
            if transaction.is_earmarked():
                if transaction.amount_cents > 0:
                    self.aipac_earmarked_cents += transaction.amount_cents
            else:
                self.aipac_own_cents += transaction.amount_cents
        if transaction.committee_id == UDP:
            if kind is TransactionKind.INDEPENDENT_EXPENDITURE_FOR:
                self.udp_for_cents += transaction.amount_cents
            elif kind is TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST:
                self.udp_against_cents += transaction.amount_cents

    @property
    def aipac_cents(self) -> int:
        return self.aipac_own_cents + self.aipac_earmarked_cents

    @property
    def total_cents(self) -> int:
        return self.contributions_cents + self.ie_for_cents + self.ie_against_cents


def money_by_candidate(
    transactions: Iterable[Transaction],
) -> defaultdict[CandidateId, CandidateMoney]:
    """Total each candidate's money. Indexing a candidate with
    no transactions yields a zeroed CandidateMoney."""
    money: defaultdict[CandidateId, CandidateMoney] = defaultdict(CandidateMoney)
    for transaction in transactions:
        if transaction.candidate_id is not None:
            money[transaction.candidate_id].add(transaction)
    return money


def corporate_pac_totals(
    transactions: Iterable[Transaction],
    committees: dict[CommitteeId, Committee],
) -> defaultdict[CandidateId, int]:
    totals: defaultdict[CandidateId, int] = defaultdict(int)
    for transaction in transactions:
        if (
            transaction.candidate_id is not None
            and transaction.kind in CONTRIBUTION_KINDS
            and transaction.committee_id in committees
            and committees[transaction.committee_id].is_corporate_pac()
        ):
            totals[transaction.candidate_id] += transaction.amount_cents
    return totals
