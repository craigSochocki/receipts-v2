"""The published tables: one frozen dataclass per table, fields in column order.

These classes are the schema. The dbt properties for the published models
are generated from them (python3 -m model.dbt_contracts): column types and
not_null from the type hints, model descriptions from the docstrings, and any
further dbt test named in a field's Annotated metadata. A published model
whose columns drift from its class fails the build.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

UNIQUE = "unique"


@dataclass(frozen=True)
class Candidate:
    """Each candidate who owns a committee, with the name as the site shows it.

    office is FEC's office code: H for the House, S for the Senate.

    filed_name is the name as filed and never changes; display_name is how it is shown.
    is_incumbent is FEC's incumbent/challenger/open-seat code read as incumbent or not.
    FEC files some candidates with a blank name, party or district. Those stay None and the
    site shows "not filed" (Craig, Dec 6).
    """

    candidate_id: Annotated[str, UNIQUE]
    office: str
    filed_name: str | None
    display_name: str | None
    party: str | None
    state: str
    district: str | None
    is_incumbent: bool


@dataclass(frozen=True)
class Committee:
    """Each candidate committee, principal (P) or authorized (A), under the candidate ID that owns it.

    has_other_candidate_ids marks a committee FEC also links to other candidate IDs, usually the
    same person filed under several. Its money is counted once, under candidate_id.
    """

    candidate_id: str
    office: str
    committee_id: Annotated[str, UNIQUE]
    designation: str
    has_other_candidate_ids: bool


@dataclass(frozen=True)
class Contribution:
    """One row per filed contribution to a candidate, from individuals and committees.

    donor_kind is individual, committee, or refund: the candidate committee's refund to a PAC,
    shown as a negative amount beside the gift it returns. A memo row (is_memo) is kept but left
    out of every total.
    """

    source_id: Annotated[str, UNIQUE]  # FEC SUB_ID; publish-blocking check
    source_file: str
    candidate_id: str
    office: str
    committee_id: str
    donor_kind: str
    donor_committee_id: str | None
    contributor_name: str | None
    city: str | None
    employer: str | None
    contribution_date: date | None
    amount_cents: int
    is_memo: bool
    image_number: str | None
    file_number: str


@dataclass(frozen=True)
class CandidateTotals:
    """Each candidate's money; null, not 0, when nothing is filed yet.

    fec_summary_status says whether FEC's raw gift rows agree with FEC's own summary:
    matches, behind, filings_disagree or summary_missing. as_of is the latest end of FEC's summary
    coverage; rows_thru is the latest gift date among the rows counted here. FILED THRU shows both.
    """

    candidate_id: str
    office: str
    individual_itemized_cents: int | None
    individual_unitemized_cents: int | None  # gifts of $200 or less, which FEC only reports as a summary total
    fec_summary_status: str
    committee_contributions_cents: int | None
    as_of: date | None
    rows_thru: date | None


@dataclass(frozen=True)
class DonorBloc:
    """Each donor committee a bloc rule matches, with the rule in plain words."""

    donor_committee_id: str
    bloc: str
    rule: str


@dataclass(frozen=True)
class CandidateBlocMoney:
    """Committee money to each candidate by bloc, memo rows left out."""

    candidate_id: str
    office: str
    bloc: str
    rule: str
    amount_cents: int
    contribution_count: int


@dataclass(frozen=True)
class OutsideSpending:
    """One row per independent expenditure for or against a House or Senate candidate, every cycle loaded.

    This cycle comes from FEC's itemized file as last amended; older cycles from pas2's 24E and 24A rows.
    stance is support or oppose. election is the election the spender filed it under: primary, general,
    special, runoff, convention or other. spender_is_party marks a party committee (FEC types X and Y).
    source_id is the itemized row's filing and transaction ID, or pas2's SUB_ID. Paper filings from
    before electronic filing carry no FEC file number; image_number still links their page.
    """

    cycle: int
    spender_committee_id: str
    spender_is_party: bool
    candidate_id: str
    stance: str
    election: str | None
    amount_cents: int
    expenditure_date: date | None
    file_number: str | None
    transaction_id: str | None
    image_number: str | None
    source_id: Annotated[str, UNIQUE]
    source_file: str


@dataclass(frozen=True)
class RaceResult:
    """One row per candidate in each House and Senate race in Call the Map's general election file.

    chamber is H or S; district is FEC's, 00 for Senate and at-large seats. outcome is won, lost or not_final,
    and status is the race's: final, called or counting. called_utc is when Call the Map called it. A race in
    results/calls.py takes the hand call's votes and winner. candidate_id is the FEC candidate the matcher
    found, by match_route override, exact or scored; null when it found no sure match.
    """

    race_id: str
    chamber: str
    state: str
    district: str
    ballot_name: str
    party: str
    votes: int | None
    share_pct: Decimal | None
    outcome: str
    status: str
    reason: str
    called_utc: datetime | None
    candidate_id: str | None
    match_route: str | None
    source: str
    source_url: str


@dataclass(frozen=True)
class Seat:
    """Every House and Senate seat in the 119th and 120th Congresses, and who holds or has won it.

    chamber is H or S; a House seat has its district (00 at-large), a Senate seat its senate_class.
    basis says how the holder got there: sworn (on the roster), certified or called (a Call the Map
    winner before January 3, 2027), carried_over (a senator whose term runs on), not_decided (with
    reason), or vacant. party is as the roster files it, or the winner's party spelled out. caucus is
    set only for members who caucus with another party. race_id names the race a winner came from.
    Delegates are left out: 435 House seats and 100 Senate seats each Congress.
    """

    congress: int
    chamber: str
    state: str
    district: str | None
    senate_class: int | None
    bioguide_id: str | None
    candidate_id: str | None
    name: str | None
    party: str | None
    caucus: str | None
    basis: str
    reason: str | None
    race_id: str | None


@dataclass(frozen=True)
class MemberMark:
    """Each member's two clean marks per Congress, by Craig's clean rule, with the money behind them.

    mark_kind is current (the term's own elections, years like 2023-2026) or career (every FEC cycle loaded,
    years "career"). mark is clean, not_clean or no_money; reasons lists what broke it. The cents columns are
    0 when there was none. rule is the clean rule in plain words. Published so the ask box can read the marks
    (live-layer plan choice 2).
    """

    congress: int
    candidate_id: str
    mark_kind: str
    years: str
    corporate_pac_kept_cents: int
    aipac_kept_cents: int
    refunded_cents: int
    udp_for_cents: int
    outside_for_cents: int
    outside_against_opponents_cents: int
    party_outside_cents: int
    mark: str
    reasons: str | None
    rule: str


@dataclass(frozen=True)
class EmployerGifts:
    """Individual gifts to each candidate summed by the employer the giver filed, this cycle.

    employer is as filed, trimmed and upper-cased; spellings are not merged, so "ACME" and "ACME CORP" stay
    apart. null means no employer was filed. The rows are the itemized gifts the member totals count (types 15
    and 15E, memos left out). rows_thru is the latest gift date among them. Published for the ask box, which
    can't hold single gifts on the free plan (live-layer plan choice 2).
    """

    candidate_id: str
    office: str
    employer: str | None
    amount_cents: int
    contribution_count: int
    rows_thru: date | None


@dataclass(frozen=True)
class FloorScheduleItem:
    """Each item on the House's weekly floor schedule, one row per item per week, as posted.

    chamber is H; the Senate's floor log joins later as S. category is suspension, rule or may_be_considered,
    as the House sorts it. bill_key is null for an item that is not one bill, such as a Senate amendment to a
    House bill, and such an item gets no forecast. An item pulled from the week keeps its row with removed_at.
    saved_sha256 is the SHA-256 of the saved copy of the week's file the row was read from.
    """

    chamber: str
    congress: int
    week_date: date
    item_id: str
    category: str
    legis_num: str
    bill_key: str | None
    floor_text: str
    added_at: datetime
    removed_at: datetime | None
    source_url: str
    saved_sha256: str


PUBLISHED: dict[str, type] = {
    "candidates": Candidate,
    "committees": Committee,
    "contributions": Contribution,
    "candidate_totals": CandidateTotals,
    "donor_blocs": DonorBloc,
    "candidate_bloc_money": CandidateBlocMoney,
    "outside_spending": OutsideSpending,
    "race_results": RaceResult,
    "seats": Seat,
    "member_marks": MemberMark,
    "employer_gifts": EmployerGifts,
    "floor_schedule": FloorScheduleItem,
}
