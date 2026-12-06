"""Operating expenditures: what committees spend to run and
campaign, one itemized disbursement per row, as the spending
committee reported it on Schedule B and its form equivalents.

Each row names the payee and carries the filer's own purpose
text and disbursement category. Amounts are exact integer
cents and keep their sign.
"""

from dataclasses import dataclass
from datetime import date

from fec.committee import CommitteeId


@dataclass(frozen=True)
class OperatingExpenditure:
    sub_id: int
    committee_id: CommitteeId  # the committee that spent and reported it
    payee_name: str
    purpose: str
    category: str  # the FEC disbursement category code, as filed
    category_description: str
    date: date | None
    amount_cents: int
    memo_entry: bool
