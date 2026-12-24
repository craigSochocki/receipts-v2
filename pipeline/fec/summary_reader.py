"""The candidate summary reader: file rows in, summaries out.

webl and weball share one layout, so one reader serves both.
This is the only place the files' raw strings exist. Most of
the layout's thirty columns are not read: transfers, loans,
and offsets are filing detail; the summary facts are the
candidate, the party, and the four totals.
"""

from decimal import Decimal

from fec.candidate import CandidateId, Party
from fec.candidate_summary import CandidateSummary

CANDIDATE, NAME, PARTY, RECEIPTS, DISBURSEMENTS, CASH_ON_HAND, DEBTS = 0, 1, 4, 5, 7, 10, 11


def to_summary(fields: list[str]) -> CandidateSummary:
    return CandidateSummary(
        candidate_id=CandidateId(fields[CANDIDATE]),
        name=fields[NAME],
        party=Party.from_filing(fields[PARTY]),
        receipts_cents=cents(fields[RECEIPTS]),
        disbursements_cents=cents(fields[DISBURSEMENTS]),
        cash_on_hand_cents=cents(fields[CASH_ON_HAND]),
        debts_cents=cents(fields[DEBTS]),
    )


def cents(raw: str) -> int:
    return int(Decimal(raw) * 100) if raw else 0
