"""The published tables: one frozen dataclass per table, fields in column order.

These classes are the schema. The dbt contracts are generated from them
(python3 -m model.dbt_contracts), so a published model whose columns drift
from its class fails the build.
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class HouseCommittee:
    candidate_id: str
    committee_id: str
    designation: str


@dataclass(frozen=True)
class HouseContribution:
    source_id: str
    source_file: str
    candidate_id: str
    committee_id: str
    donor_kind: str
    donor_committee_id: str | None
    contributor_name: str | None
    employer: str | None
    contribution_date: date | None
    amount_cents: int
    is_memo: bool
    image_number: str | None


@dataclass(frozen=True)
class HouseCandidateTotals:
    candidate_id: str
    individual_itemized_cents: int | None
    committee_contributions_cents: int | None
    as_of: date | None


@dataclass(frozen=True)
class DonorBloc:
    donor_committee_id: str
    bloc: str
    rule: str


@dataclass(frozen=True)
class CandidateBlocMoney:
    candidate_id: str
    bloc: str
    rule: str
    amount_cents: int
    contribution_count: int


PUBLISHED: dict[str, type] = {
    "house_committees": HouseCommittee,
    "house_contributions": HouseContribution,
    "house_candidate_totals": HouseCandidateTotals,
    "donor_blocs": DonorBloc,
    "house_candidate_bloc_money": CandidateBlocMoney,
}
