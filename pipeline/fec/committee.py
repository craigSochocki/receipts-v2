"""Committees, as the domain sees them.

Nothing here knows the committee master file exists. A Committee is
built from facts; the reader that translates file rows into
Committees is the only place raw FEC strings appear.
"""

import re
from dataclasses import dataclass

from fec.coded_enum import CodedEnum
from fec.seeds import seed_codes


@dataclass(frozen=True)
class CommitteeId:
    """An FEC committee ID: the letter C followed by eight digits."""

    value: str

    def __post_init__(self) -> None:
        if not re.fullmatch(r"C\d{8}", self.value):
            raise ValueError(f"Not a committee ID: {self.value!r}")


class CommitteeType(CodedEnum):
    """The FEC's committee type codes, as they appear in the file."""

    UNKNOWN = ("", "The file does not state a type for this committee.")
    COMMUNICATION_COST = ("C", "A corporation or union reporting what it spent communicating with its own members.")
    ELECTIONEERING_COMMUNICATION = ("E", "A filer reporting electioneering communications: broadcast ads naming a candidate near an election.")
    HOUSE = ("H", "A candidate's principal campaign committee for the U.S. House.")
    INDEPENDENT_EXPENDITURE_FILER = ("I", "A person or group reporting independent expenditures, not itself a registered committee.")
    PAC_NONQUALIFIED = ("N", "A PAC that has not yet met the FEC's requirements to qualify.")
    SUPER_PAC = ("O", "An independent expenditure-only committee: raises unlimited sums, spends only on independent ads, never gives to a candidate directly.")
    PRESIDENTIAL = ("P", "A candidate's principal campaign committee for President.")
    PAC_QUALIFIED = ("Q", "A PAC that has qualified: registered at least six months, at least 50 donors, and contributions to at least five candidates.")
    SENATE = ("S", "A candidate's principal campaign committee for the U.S. Senate.")
    SINGLE_CANDIDATE_INDEPENDENT_EXPENDITURE = ("U", "A super PAC devoted to a single candidate.")
    HYBRID_PAC_NONQUALIFIED = ("V", "A hybrid (Carey) PAC, not yet qualified: a regular PAC account plus a separate account taking unlimited money for independent ads.")
    HYBRID_PAC_QUALIFIED = ("W", "A hybrid (Carey) PAC that has qualified: a regular PAC account plus a separate account taking unlimited money for independent ads.")
    PARTY_NONQUALIFIED = ("X", "A political party committee that has not yet qualified.")
    PARTY_QUALIFIED = ("Y", "A political party committee that has qualified.")


class OrganizationType(CodedEnum):
    """The kind of organization a committee is connected to, as the file states it."""

    UNKNOWN = ("", "The file does not state an organization type for this committee.")
    CORPORATION = ("C", "A corporation.")
    INAUGURAL = ("I", "The file uses this code once, for an inaugural committee.")
    LABOR_ORGANIZATION = ("L", "A labor organization.")
    MEMBERSHIP_ORGANIZATION = ("M", "A membership organization.")
    TRADE_ASSOCIATION = ("T", "A trade association.")
    COOPERATIVE = ("V", "A cooperative.")
    CORPORATION_WITHOUT_CAPITAL_STOCK = ("W", "A corporation without capital stock, such as a mutual insurer.")


CORPORATE_PAC_TYPES = frozenset(
    map(CommitteeType.from_code, seed_codes("corporate_pac_codes", "committee_type"))
)
CORPORATE_PAC_ORGANIZATION_TYPES = frozenset(
    map(OrganizationType.from_code, seed_codes("corporate_pac_codes", "organization_type"))
)


@dataclass(frozen=True)
class Committee:
    id: CommitteeId
    name: str
    committee_type: CommitteeType
    organization_type: OrganizationType

    def is_super_pac(self) -> bool:
        return self.committee_type is CommitteeType.SUPER_PAC

    def is_corporate_pac(self) -> bool:
        return (
            self.committee_type in CORPORATE_PAC_TYPES
            and self.organization_type in CORPORATE_PAC_ORGANIZATION_TYPES
        )
