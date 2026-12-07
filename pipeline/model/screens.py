"""The screen files: one frozen dataclass per file the site loads, fields in the order written.

These classes are the schema for every JSON file a snapshot holds. The site's TypeScript
types are generated from them (python3 -m model.typescript), and the publish step checks
each file against its class before it is stored.

Money is integer cents. A figure with nothing filed yet is None, so the site shows dashes.
figures lists every number and verdict a screen shows; "figures changed since" compares
these lists and nothing else.
"""

from dataclasses import dataclass
from datetime import date
from typing import Literal


@dataclass(frozen=True)
class Figure:
    key: str
    label: str
    value: int | None


@dataclass(frozen=True)
class BlocLine:
    bloc: str
    rule: str
    amount_cents: int
    contribution_count: int


@dataclass(frozen=True)
class LedgerPageRef:
    path: str
    committee_id: str
    file_number: str
    page: int
    rows: int


@dataclass(frozen=True)
class MemberScreen:
    """A House or Senate candidate's money record.

    filed_thru is the latest gift counted; summary_as_of is the end of FEC's summary coverage.
    The footer shows both (Craig, Dec 6). summary_status is the never-blocking mark.
    display_name, party and district are None where FEC's filing leaves them blank; the site
    shows "not filed".
    """

    schema: Literal["member/1"]
    candidate_id: str
    display_name: str | None
    party: str | None
    state: str
    district: str | None
    is_incumbent: bool
    filed_thru: date | None
    summary_as_of: date | None
    summary_status: str
    figures: tuple[Figure, ...]
    blocs: tuple[BlocLine, ...]
    ledger_pages: tuple[LedgerPageRef, ...]


@dataclass(frozen=True)
class LedgerRow:
    """One filed gift. City is shown as filed; ZIP and state are left out (Craig, Dec 6)."""

    source_id: str
    source_file: str
    image_number: str | None
    file_number: str
    contributor_name: str | None
    city: str | None
    employer: str | None
    contribution_date: date | None
    amount_cents: int
    is_memo: bool
    donor_committee_id: str | None
    blocs: tuple[str, ...]


@dataclass(frozen=True)
class LedgerPage:
    """Up to 1,000 rows of one filing to one candidate's committee, ordered by source_id.

    A filing never changes once filed, so a page's bytes never change and it is stored once.
    filed_thru is the latest gift date on this page, for the same reason.
    """

    schema: Literal["ledger/1"]
    candidate_id: str
    committee_id: str
    file_number: str
    page: int
    filed_thru: date | None
    rows: tuple[LedgerRow, ...]


@dataclass(frozen=True)
class BlocMatch:
    bloc: str
    rule: str


@dataclass(frozen=True)
class DonorRecipient:
    candidate_id: str
    display_name: str | None
    amount_cents: int
    contribution_count: int


@dataclass(frozen=True)
class DonorScreen:
    """A committee that gave to House or Senate candidates, and who got its money."""

    schema: Literal["donor/1"]
    committee_id: str
    name: str | None
    blocs: tuple[BlocMatch, ...]
    filed_thru: date | None
    figures: tuple[Figure, ...]
    recipients: tuple[DonorRecipient, ...]


@dataclass(frozen=True)
class PartyLine:
    party: str | None
    seats: int
    amount_cents: int | None


@dataclass(frozen=True)
class StoryScreen:
    """The funding story's money steps.

    Seats count incumbents running again, by party, until the next step's seats per Congress
    replace them (Craig, Dec 6).
    """

    schema: Literal["story/1"]
    filed_thru: date | None
    summary_as_of: date | None
    seats_basis: Literal["incumbents_running"]
    figures: tuple[Figure, ...]
    parties: tuple[PartyLine, ...]
    individual_cents: int | None
    committee_cents: int | None
    blocs: tuple[BlocLine, ...]


SCREENS: dict[str, type] = {
    "member_screens": MemberScreen,
    "ledger_pages": LedgerPage,
    "donor_screens": DonorScreen,
    "story_screen": StoryScreen,
}
