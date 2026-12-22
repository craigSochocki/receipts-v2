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
    candidate_matched_by is filed when the spender filed the candidate ID, or name and race when the row named no ID
    and exactly one candidate in the race the spender filed (office, state, House district) has its last name.
    source_id is the itemized row's filing and transaction ID, or pas2's SUB_ID. Paper filings from
    before electronic filing carry no FEC file number; image_number still links their page.
    """

    cycle: int
    spender_committee_id: str
    spender_is_party: bool
    candidate_id: str
    candidate_matched_by: str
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
class MemberFunding:
    """Funding score: 100 minus the share of the money raised in this window that came from corporate PACs, AIPAC, or UDP spending for them ([dirty_share: a percent] of [money_raised: dollars and cents])."""

    congress: int
    candidate_id: str
    mark_kind: str
    score: Decimal | None
    reason: str | None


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
class RollCall:
    """Every House and Senate roll call from the 115th Congress on, with the kind of vote the swipe rule counts.

    swipe_kind is passage, concur, conference_report, veto_override or amendment when the rule counts the vote
    (votes plan choice 2), else null. roll_call_kind is the swipe_kind when the rule counts the vote, else the
    procedural kind the verdict's tier table names (cloture_passage, table_bill, table_amendment, recommit, rule,
    previous_question or cloture_proceed), else other. bill_key is "<congress>-<type>-<number>", e.g. 119-hr-9999, null when the file
    names no bill. document and title are as the Clerk (legis-num, vote-desc) or the Senate (document name, vote
    title) print them; amendment_key names the amendment in amendments when the vote was on one, else null. The
    counts are the file's own totals (null where it prints none, as in a Speaker election), the Senate's absent
    counted as not_voting. source_url is the House or Senate file the row came from.
    """

    chamber: str
    congress: int
    session: int
    roll_number: int
    vote_date: date
    question: str
    result: str | None
    swipe_kind: str | None
    roll_call_kind: str
    bill_key: str | None
    amendment_key: str | None
    document: str | None
    title: str | None
    yea: int | None
    nay: int | None
    present: int | None
    not_voting: int | None
    source_url: str


@dataclass(frozen=True)
class Vote:
    """Each member's position on each roll call, joined to their Bioguide ID through the roster.

    Every roll call publishes, counted or not (bills remodel step 3): the swipe rule filters at read time, on
    roll_calls.swipe_kind, not here. position is yes, no, present or not_voting (Aye and Guilty read yes, No and
    Not Guilty read no, any Present wording reads present), or null where the filed value is not a position (a
    Speaker election prints a name); position_as_filed always keeps the word the file prints. A null position
    anywhere else blocks the build (assert_vote_positions_recognized), so a new wording is never guessed.
    member_id is the ID as filed: the Bioguide ID in the House files, the Senate's LIS ID in the Senate files.
    A vote whose member the roster lacks blocks the build, so bioguide_id is never null; a member-elect never
    sworn in (listed in members_never_sworn) is left out. Loaded into D1 for the ask box (Craig, Dec 21, 2026).
    """

    chamber: str
    congress: int
    session: int
    roll_number: int
    member_id: str
    bioguide_id: str
    party: str | None
    state: str | None
    position: str | None
    position_as_filed: str


@dataclass(frozen=True)
class Bill:
    """Each bill a roll call names, one row, built from the vote files themselves (BILLS_MODEL.md, step 2).

    bill_key is "<congress>-<type>-<number>", e.g. 119-hr-9999, the key roll_calls.bill_key points at.
    title_as_printed is the title on the bill's newest final roll call (passage, concur, conference report
    or veto override), else on its newest roll call: the vote files' own words, not GovInfo's. The GovInfo
    record lives in bill_details. Loaded into D1 with roll_calls (Craig, Dec 9, 2026).
    """

    bill_key: Annotated[str, UNIQUE]
    congress: int
    bill_type: str
    bill_number: int
    title_as_printed: str | None


@dataclass(frozen=True)
class BillDetails:
    """Each fetched bill's GovInfo Bill Status record, one row (BILLS_MODEL.md, step 2).

    bill_key points at bills. summary_text is the newest CRS summary as plain text and
    summary_first_sentence its first sentence; both are None while CRS has written none. title is the
    display title, short_title the short one when the bill has any. congressgov_url is the bill's page on
    Congress.gov, source_url the Bill Status file the row came from. A bill with no row here has not been
    fetched, never does not exist. Loaded into D1 with bills (Craig, Dec 9, 2026).
    """

    bill_key: Annotated[str, UNIQUE]
    congress: int
    bill_type: str
    bill_number: int
    title: str
    short_title: str | None
    summary_text: str | None
    summary_first_sentence: str | None
    policy_area: str | None
    sponsor_bioguide_id: str | None
    cosponsor_count: int | None
    introduced_on: date | None
    latest_action_on: date | None
    latest_action: str | None
    congressgov_url: str
    source_url: str


@dataclass(frozen=True)
class Amendment:
    """Each amendment a counted roll call voted on (BILLS_MODEL.md, step 1).

    amendment_key is "<congress>-<chamber>-<number>", e.g. 119-s-2360, the number as filed: the Senate's
    "S.Amdt. 2360" reads 2360, the House Clerk's amendment-num reads as printed. bill_key is the bill the
    amendment amends, null when the file names none (a second-degree amendment names another amendment).
    author is as the Clerk prints it ("Grothman of Wisconsin Part A Amendment No. 316"); the Senate file
    prints no author. purpose is the Senate's; the House file prints none.
    """

    amendment_key: Annotated[str, UNIQUE]
    congress: int
    chamber: str
    amendment_number: str
    bill_key: str | None
    author: str | None
    purpose: str | None
    description: str | None
    billstatus_purpose: str | None
    billstatus_number: str | None


@dataclass(frozen=True)
class MemberScoredProceduralVotes:
    """A procedural vote counts only when it was the member's last word on the bill: they cast no later final vote on it, and no later procedural vote. It counts for less than a final vote ([weight: a weight]), by how directly it decided the bill. We do not yet check whether the bill's text was replaced after the vote. The Senate majority leader's no on a failed vote to start or end debate is not scored: only the winning side can ask for the vote again, so leaders often vote no on a bill they support."""

    chamber: str
    congress: int
    session: int
    roll_number: int
    bill_key: str
    bioguide_id: str
    kind: str
    side: str
    weight: Decimal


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
    "member_funding": MemberFunding,
    "member_scored_procedural_votes": MemberScoredProceduralVotes,
    "employer_gifts": EmployerGifts,
    "roll_calls": RollCall,
    "votes": Vote,
    "bills": Bill,
    "bill_details": BillDetails,
    "amendments": Amendment,
}
