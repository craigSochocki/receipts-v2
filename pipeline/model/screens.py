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
class TopDonor:
    """One of a member's ten biggest givers by what was kept (memos left out, refunds netted).

    A committee is one giver by its ID; a person is one giver by name and city.
    """

    name: str
    kind: str
    committee_id: str | None
    city: str | None
    amount_cents: int
    gift_count: int
    blocs: tuple[str, ...]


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
    top_donors: tuple[TopDonor, ...]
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
    amount_cents: int | None


@dataclass(frozen=True)
class SeatLine:
    """One seat, in seating order. party and name are null for a seat nobody holds or has won yet."""

    seat: str  # state and district (MI-01), or state and Senate class (MI-S2)
    party: str | None
    caucus: str | None
    name: str | None
    candidate_id: str | None
    basis: str  # sworn, vacant, carried_over, certified, called or not_decided
    money_matched: bool
    current_mark: str | None  # clean, not_clean or no_money: Clean, the current term
    current_years: str | None  # the years Clean judged, such as 2023-2026
    career_mark: str | None  # the same, for Career Clean: all FEC history


@dataclass(frozen=True)
class CongressLine:
    congress: int
    chamber: str  # H or S
    seats: tuple[SeatLine, ...]
    figures: tuple[Figure, ...]


@dataclass(frozen=True)
class Credit:
    text: str
    url: str | None


@dataclass(frozen=True)
class StoryScreen:
    """The funding story: the House's money steps, and every House and Senate seat in the 119th
    and 120th Congresses with its party and both clean marks. results_as_of is Call the Map's
    latest count update; credits are shown wherever its results appear.
    """

    schema: Literal["story/2"]
    filed_thru: date | None
    summary_as_of: date | None
    results_as_of: str | None
    figures: tuple[Figure, ...]
    parties: tuple[PartyLine, ...]
    individual_cents: int | None
    committee_cents: int | None
    blocs: tuple[BlocLine, ...]
    congresses: tuple[CongressLine, ...]
    credits: tuple[Credit, ...]


@dataclass(frozen=True)
class RaceCount:
    chamber: str  # H or S
    races: int
    decided: int  # final or called
    still_open: int  # counting, or headed to a runoff or recount


@dataclass(frozen=True)
class RaceLine:
    race_id: str
    chamber: str
    title: str
    status: str
    reason: str | None  # the file's word for an undecided race: runoff, recount
    winner: str | None  # the ballot name of the winner, when the race is decided
    party: str | None  # the winner's party letter, as the file prints it


@dataclass(frozen=True)
class RosterLine:
    chamber: str
    party: str
    members: int


@dataclass(frozen=True)
class SenatorMoney:
    """A senator serving now, with the gifts to the campaign committees they own this cycle."""

    candidate_id: str
    display_name: str | None
    state: str
    party: str | None  # as congress-legislators lists it
    raised_cents: int | None  # itemized individual gifts plus committee gifts, as on the member page
    pac_cents: int  # gifts from PACs: FEC committee types N, Q, V and W
    corporate_pac_cents: int  # the part of pac_cents from PACs sponsored by a corporation


@dataclass(frozen=True)
class PreviewScreen:
    """A hidden preview of what the incoming Congress step has unlocked so far, for Craig to check.

    Results are Call the Map's, unofficial until each state certifies. The roster is the members
    serving on the run date, from congress-legislators. Senators come ordered by PAC share of money raised,
    a preview order, not the Clean mark.
    """

    schema: Literal["preview/1"]
    filed_thru: date | None  # the latest gift date among the senators' rows
    race_counts: tuple[RaceCount, ...]
    races: tuple[RaceLine, ...]
    roster: tuple[RosterLine, ...]
    roster_as_of: date
    senators: tuple[SenatorMoney, ...]


@dataclass(frozen=True)
class PartyTally:
    party: str  # the letter the vote file prints: D, R, I
    yea: int  # Yea and Aye
    nay: int  # Nay and No
    present: int
    not_voting: int


@dataclass(frozen=True)
class RollCallLine:
    congress: int
    session: int
    chamber: str  # H or S
    roll_number: int
    vote_date: date
    question: str
    result: str | None  # blank on a quorum call
    legis_num: str | None  # as printed: "H R 6644" (House), "S. 9999" or "PN9999" (Senate)
    description: str | None  # the Clerk's vote-desc or the Senate's vote title
    # The file's own totals; None when it prints none, as in a Speaker election.
    yea: int | None
    nay: int | None
    present: int | None
    not_voting: int | None
    by_party: tuple[PartyTally, ...]
    source_url: str  # the Clerk's or the Senate's vote file


@dataclass(frozen=True)
class VotesScreen:
    """A hidden preview of the votes step's first slice, for Craig to check: each chamber's 25 newest roll calls.

    Not the ranked swipe list. That needs bills, lobbying and the swipe rule, which come later in the votes build.
    """

    schema: Literal["votes/1"]
    filed_thru: date | None  # the newest roll call's date
    roll_calls: tuple[RollCallLine, ...]


@dataclass(frozen=True)
class ExploreSeat:
    """One seat of the current Congress, with this cycle's money to the candidate who holds or won it.

    Sums stay null when nothing is filed, and for a seat with no winner yet, so the site can show dashes.
    """

    chamber: str  # H or S
    seat: str  # as on the story's seat lines: MI-01, or MI-S2
    party: str | None
    caucus: str | None
    name: str | None
    candidate_id: str | None
    individual_itemized_cents: int | None
    individual_unitemized_cents: int | None  # gifts of $200 or less, from FEC's committee summaries
    aipac_earmark_cents: int | None  # AIPAC's earmarks, already inside individual_itemized_cents
    committee_contributions_cents: int | None
    blocs: tuple[BlocLine, ...]  # gifts from committees matched to a bloc, by the bloc's published rule
    current_mark: str | None  # clean, not_clean or no_money: Clean, the current term
    career_mark: str | None  # the same, for Career Clean: all FEC history


@dataclass(frozen=True)
class ExploreScreen:
    """Every seat of the current Congress with its money, for the explore screen's filter chips,
    which run in the browser (live-layer plan, choice 1). The current Congress is the newest one
    in the seats table: the 120th, from Call the Map's winners until it is sworn in on January 3.
    """

    schema: Literal["explore/1"]
    filed_thru: date | None  # the latest gift date among the seats' rows
    summary_as_of: date | None  # the latest FEC report date among them
    congress: int
    seats: tuple[ExploreSeat, ...]
    figures: tuple[Figure, ...]


@dataclass(frozen=True)
class DonorIndexLine:
    committee_id: str
    name: str | None
    blocs: tuple[BlocMatch, ...]
    given_cents: int  # to House and Senate candidates, this cycle
    recipient_count: int


@dataclass(frozen=True)
class DonorIndexScreen:
    """The committees that gave the most to House and Senate candidates this cycle, most first,
    for the explore screen's Donors tab. Each one's own file is donors/<committee_id>.json.
    """

    schema: Literal["donors/1"]
    filed_thru: date | None  # the latest gift date among the listed committees' rows
    donor_count: int  # every committee that gave, listed or not
    donors: tuple[DonorIndexLine, ...]


@dataclass(frozen=True)
class ReviewItem:
    """One proposal waiting in the blind review queue: a letter, poll or statement and the bill an
    AI finder matched it to. Names, party tags and party words of anyone speaking are hidden."""

    item_id: str
    item_kind: str  # funder_letter, poll, ces_item, statement, whats_in_it or anti_democracy
    source_name: str | None  # the funder or pollster; never a person
    said_on: date | None
    source_url: str | None  # None when a person had to be hidden: a campaign site's address names them
    exact_text: str
    bill_key: str | None  # 118-hr-2882
    bill_title: str | None
    bill_summary: str | None
    proposed_side: str | None  # for or against
    match_type: str  # named_the_bill or on_what_it_does
    reasoning: str
    proposed_on: date | None


@dataclass(frozen=True)
class ReviewScreen:
    """The blind review queue (challengers and polls plan, Task 1). Craig makes each call on the locked review
    page; the nightly copies it into rules/seeds/review_decisions.csv, and an approved row publishes with its reason."""

    schema: Literal["review/1"]
    filed_thru: date | None  # the newest proposal's date
    items: tuple[ReviewItem, ...]
@dataclass(frozen=True)
class AskSample:
    """One sample question with its answer, made the way the ask box makes one (live-layer plan, Task 10)."""

    question: str
    query: str  # runs as written on the ask box's D1 views, so Share can rerun it there
    columns: tuple[str, ...]  # the query's columns, in order; empty when it found no rows
    rows: tuple[dict[str, str | int | None], ...]


@dataclass(frozen=True)
class AskSamplesScreen:
    """The ask box's sample questions, answered by the nightly build so they cost no AI call and
    still show when the box is busy or a question can't be answered. The questions and their
    queries are in pipeline/dbt/seeds/ask_sample_questions.csv.
    """

    schema: Literal["ask-samples/1"]
    filed_thru: date | None  # the latest gift date among the member totals the samples read
    samples: tuple[AskSample, ...]


@dataclass(frozen=True)
class CountedRollCall:
    """One roll call the swipe rule counts, as the member votes files refer to it by roll key.

    roll is "<congress>-<session>-<chamber>-<roll number>", e.g. 119-2-H-23. swipe_kind is passage, concur,
    conference_report, veto_override or amendment. document and title are as the Clerk or the Senate print them.
    The counts are the file's own totals, null where it prints none. source_url is the Clerk's or the Senate's vote file.
    """

    roll: str
    congress: int
    session: int
    chamber: str  # H or S
    roll_number: int
    vote_date: date
    question: str
    result: str | None
    swipe_kind: str
    bill_key: str | None
    document: str | None
    title: str | None
    amendment_purpose: str | None
    yea: int | None
    nay: int | None
    present: int | None
    not_voting: int | None
    source_url: str
    by_party: tuple[PartyTally, ...]  # each party's split, as the vote file prints the members' parties


@dataclass(frozen=True)
class RollCallsScreen:
    """The counted roll calls of the sitting Congress and the one before it, newest first."""

    schema: Literal["roll-calls/1"]
    filed_thru: date | None  # the newest roll call's date
    roll_calls: tuple[CountedRollCall, ...]


@dataclass(frozen=True)
class MemberVoteLine:
    roll: str  # a roll key from roll-calls.json
    position: str  # yes, no, present or not_voting


@dataclass(frozen=True)
class ProceduralVoteLine:
    """One procedural vote on a bill the visitor can rate: those that count in the verdict (rules/rrl/votes.rrl), and
    two kinds that are shown at weight 0 and not scored.

    side is for or against the bill, and weight is against a final vote at 1. leader_no marks the Senate majority
    leader's no on a failed cloture vote, one of the two. The other is a vote to kill an amendment (kind
    table_amendment), whose side is none because nothing says whether the amendment helped the bill. Nothing checks whether the bill's text
    was replaced after the vote, so a screen that shows the score says so (Craig, Dec 22, 2026).
    """

    roll: str
    bill_key: str
    kind: str  # cloture_passage, table_bill, table_amendment, recommit, rule, previous_question or cloture_proceed
    side: str  # for, against or none
    position: str  # yes or no, as cast
    weight: float
    leader_no: bool
    vote_date: date
    title: str | None  # the vote's own title, as the chamber printed it
    question: str
    result: str
    source_url: str


@dataclass(frozen=True)
class MemberFundingScore:
    """The member's funding score (rules/rrl/funding.rrl) and the figures behind it, for the current-term Clean mark's
    window. score is null when the window has no money the formula can count; reason then says no_countable_money."""

    score: float | None
    reason: str | None  # udp_only or no_countable_money
    years: str
    corporate_pac_cents: int
    aipac_cents: int
    udp_for_cents: int
    total_raised_cents: int


@dataclass(frozen=True)
class MemberVotesScreen:
    """One member's positions on the counted roll calls in roll-calls.json, newest first.

    Keyed by the FEC candidate ID the member's seat names; votes are found by Bioguide ID, never by name.
    A member with no counted vote in the window has an empty list. funding is null when no money is on file.
    """

    schema: Literal["member-votes/1"]
    candidate_id: str
    bioguide_id: str
    filed_thru: date | None  # the date of the member's newest counted roll call
    votes: tuple[MemberVoteLine, ...]
    procedural: tuple[ProceduralVoteLine, ...]
    funding: MemberFundingScore | None


@dataclass(frozen=True)
class SwipeRoll:
    """One counted vote behind a swipe card. roll is a roll key from roll-calls.json."""

    roll: str
    chamber: str  # H or S
    kind: str  # passage, concur, conference_report, veto_override or amendment
    yea: int
    nay: int


@dataclass(frozen=True)
class SwipeFunder:
    """A lobbying client that is a funder (rules/models/lobbying/client_funders.sql) and lobbied on the bill.

    filings are the LD-2 filings on lda.gov that name the bill. A filing says a client lobbied on a bill, never for
    or against.
    """

    client_name: str
    filing_count: int
    filings: tuple[str, ...]


@dataclass(frozen=True)
class SwipeBloc:
    """How one money group's members voted on a card's counted votes: yes, no, and every other position
    (present, did not vote) as other. group is aipac, corporate, other or none, as in the funding story.
    """

    group: str
    yes: int
    no: int
    other: int


@dataclass(frozen=True)
class SwipeCard:
    """One card of the swipe, in the rule's order (rules/models/votes/swipe_bills.sql).

    card_kind is bill, or amendment for one vote on agreeing to an amendment to the bill. chambers is both, house
    or senate. margin_pct is the closer chamber's margin, yeas minus nays over yeas plus nays. reason says it in
    plain words. summary_first_sentence is the Congressional Research Service's, null where it has written none.
    amendment_purpose is the Senate's, for an amendment card. amendment_key is the amendment's key in
    amendments, for an amendment card: the join to its plain-English rendering in the explainers screen.
    blocs has each money group's votes on the card, all four
    groups, zeros included; a member the seats table does not hold is not counted.
    """

    rank: int
    card_key: str
    card_kind: str
    bill_key: str
    title: str
    short_title: str | None
    summary_first_sentence: str | None
    congressgov_url: str
    issue: str | None  # health, guns, immigration, economy or democracy; null when no dial covers the bill
    chambers: str
    margin_pct: float
    last_vote_date: date
    reason: str
    amendment_purpose: str | None
    amendment_key: str | None
    rolls: tuple[SwipeRoll, ...]
    funders: tuple[SwipeFunder, ...]
    blocs: tuple[SwipeBloc, ...]


@dataclass(frozen=True)
class VerdictScreen:
    """The ranked swipe cards: five to start, then as many more as the visitor wants.

    filed_thru is the newest vote's date. lobbying_retrieved_on is the day the lobbying filings were fetched from
    lda.gov, which the Senate Office of Public Records' terms ask a screen to cite; null where it is not known.
    """

    schema: Literal["verdict/1"]
    filed_thru: date | None
    lobbying_retrieved_on: date | None
    cards: tuple[SwipeCard, ...]


@dataclass(frozen=True)
class UpcomingItem:
    """One item on the House's weekly floor schedule, as posted, with its bill's details from GovInfo.

    category is rule, suspension or may_be_considered, as the House sorts it. legis_num and floor_text are as the
    House prints them. bill_key is null for an item that is not one bill, such as a Senate amendment to a House
    bill; its details are then null too, as they are for a bill not fetched yet. The sponsor's party and state are
    from the term they were serving when the bill was introduced. source_url is the week's schedule file.
    """

    week_date: date  # the Monday the scheduled week starts
    category: str
    legis_num: str
    bill_key: str | None
    floor_text: str
    source_url: str
    title: str | None
    short_title: str | None
    summary_first_sentence: str | None
    sponsor_name: str | None
    sponsor_party: str | None
    sponsor_state: str | None
    cosponsor_count: int | None
    latest_action: str | None
    latest_action_on: date | None
    congressgov_url: str | None


@dataclass(frozen=True)
class UpcomingScreen:
    """What the House has scheduled for this week and later, soonest first. House only: the Senate posts no
    schedule file. Items pulled from the schedule, or already decided that week, are left out.
    """

    schema: Literal["upcoming/1"]
    filed_thru: date | None  # the newest week with a posted item, whether or not it is over
    items: tuple[UpcomingItem, ...]


@dataclass(frozen=True)
class PublishedExplainer:
    """One bill's plain-English rendering, published: the plain sentences, what happens if it
    passes, and the one line for the ratings list. source names the text it was made from and
    source_hash is that text's SHA-256, so a rendering is never read as one of another text.
    question and note are the card's face, the bill as a yes-or-no question and the facts under it;
    both are null on a rendering made before the card asked one."""

    status: Literal["published"]
    plain_english: str
    if_it_passes: str
    short_line: str
    question: str | None
    note: str | None
    source: str
    source_hash: str


@dataclass(frozen=True)
class MassiveExplainer:
    """A massive bill's rendering, published: an intro sentence and the main pieces as a
    list, each piece naming a specific the summary itself contains (PLAIN_ENGLISH.md).
    A separate class, not a field on PublishedExplainer, so an ordinary bill's entry
    keeps the exact shape it first published with; the pieces exist only here."""

    status: Literal["published"]
    plain_english: str
    if_it_passes: str
    short_line: str
    main_pieces: tuple[str, ...]
    question: str | None
    note: str | None
    source: str
    source_hash: str


@dataclass(frozen=True)
class HeldExplainer:
    """A rendering the generation gates held back. Status and source hash only: the failed
    text itself never publishes (PLAIN_ENGLISH.md)."""

    status: Literal["held"]
    source_hash: str


@dataclass(frozen=True)
class UnavailableExplainer:
    """The model found too little in the bill's text to explain. Status and source hash only."""

    status: Literal["not_available"]
    source_hash: str


@dataclass(frozen=True)
class HeadlineExplainer:
    """An undo-style resolution's rendering, published with its consequence
    headline (PLAIN_ENGLISH.md): a bill with no short title whose official
    title is a Congressional Review Act or emergency-termination formula
    carries one more field, the direct consequence stated for regular
    people. A separate class, like MassiveExplainer, so an ordinary bill's
    entry keeps the exact shape it first published with."""

    status: Literal["published"]
    plain_english: str
    if_it_passes: str
    short_line: str
    headline: str
    question: str | None
    note: str | None
    source: str
    source_hash: str


@dataclass(frozen=True)
class MassiveHeadlineExplainer:
    """An undo-style resolution whose title or summary also marks it massive: it carries
    both the consequence headline and the main pieces, as H.J.Res. 89 did on Dec 22, 2026."""

    status: Literal["published"]
    plain_english: str
    if_it_passes: str
    short_line: str
    headline: str
    main_pieces: tuple[str, ...]
    question: str | None
    note: str | None
    source: str
    source_hash: str


@dataclass(frozen=True)
class PublishedAmendmentExplainer:
    """One amendment's plain-English rendering, published: what the amendment changes
    and the one line for the ratings list. No if_it_passes — the vote is on the
    amendment, not the bill. source names the text it was made from (the amendment's
    official description or purpose in its bill's GovInfo Bill Status file) and
    source_hash is that text's SHA-256."""

    status: Literal["published"]
    plain_english: str
    short_line: str
    source: str
    source_hash: str


ExplainerEntry = (
    MassiveHeadlineExplainer
    | MassiveExplainer
    | PublishedExplainer
    | HeadlineExplainer
    | HeldExplainer
    | UnavailableExplainer
)
AmendmentExplainerEntry = PublishedAmendmentExplainer | HeldExplainer | UnavailableExplainer


@dataclass(frozen=True)
class ExplainersScreen:
    """The plain-English explainers for tonight's swipe bills, keyed by bill_key so the site
    joins each entry to its verdict card (PLAIN_ENGLISH.md). A reading aid, never a fact
    source: this file is a screen, so it never enters D1 or the ask box.

    Bills the cycle doesn't generate yet have no entry, and neither does a bill not
    yet generated: an absent key already means "no rendering". Amendment renderings
    live in amendment_entries, keyed by amendment_key, apart from the bill entries:
    an amendment and its parent bill are different subjects with different sources.
    filed_thru is always None — a rendering has no filing date; every screen carries the
    field, so this one carries it empty. model is the model that made the renderings.
    """

    schema: Literal["explainers/1"]
    filed_thru: date | None
    model: str
    entries: dict[str, ExplainerEntry]
    amendment_entries: dict[str, AmendmentExplainerEntry]


@dataclass(frozen=True)
class ProfileGift:
    """One filed gift from a funder: FEC's ID for the row and the filing image it sits on. earmarked marks a donor's
    gift the funder passed on, as the member's committee filed it."""

    source_id: str
    contribution_date: date | None
    amount_cents: int
    image_number: str | None
    earmarked: bool


@dataclass(frozen=True)
class ProfileVote:
    """The member's position on one vote on a bill itself (passage, concur, conference report, veto override)."""

    roll: str
    vote_date: date
    question: str | None
    position: str  # yes, no, present or not_voting
    source_url: str | None


@dataclass(frozen=True)
class ProfileBill:
    """A bill the funder lobbied on and the member voted on. filings are the LD-2 filings on lda.gov that name it;
    a filing says a client lobbied on a bill, never for or against."""

    bill_key: str
    title: str
    congressgov_url: str | None
    filings: tuple[str, ...]
    votes: tuple[ProfileVote, ...]


@dataclass(frozen=True)
class ProfileDonorBloc:
    """Money a conduit passed on from donors in one donor bloc: the bloc whose PACs got most of each donor's PAC money
    this cycle. "No PACs" holds donors who gave to no PAC; "Donors not named in filings" is the conduit's own checks.
    donors counts donors as near as names and ZIP codes allow."""

    name: str
    amount_cents: int
    donors: int


@dataclass(frozen=True)
class ProfileFunder:
    """A committee that gave to the member, refunds netted and memos left out. lobbied_bill_count counts every bill
    its sponsor lobbied on; bills holds only those the member voted on. challenger_amount_cents is what it gave the
    challenger, null where it gave nothing. A conduit (Democracy Engine) carries donor_count, the donors it passed
    gifts on from, and donor_blocs, its money split by donor bloc; other funders carry null and none."""

    committee_id: str
    name: str
    amount_cents: int
    gift_count: int
    gifts: tuple[ProfileGift, ...]
    challenger_amount_cents: int | None
    lobbied_bill_count: int
    bills: tuple[ProfileBill, ...]
    donor_count: int | None
    donor_blocs: tuple[ProfileDonorBloc, ...]


@dataclass(frozen=True)
class ProfileChallenger:
    """The candidate who filed for the member's seat in its next election and raised the most this cycle."""

    candidate_id: str
    display_name: str | None
    party: str | None
    raised_cents: int | None


@dataclass(frozen=True)
class ProfileClaim:
    """One claim in a summary sentence, written [text](fact_id) in the sentence. detail is the exact figure or
    record the chip opens to; link is where the records live: a page on the site or a section of the profile."""

    fact_id: str
    text: str
    detail: str
    link: str | None


@dataclass(frozen=True)
class ProfileSentence:
    text: str
    claims: tuple[ProfileClaim, ...]


@dataclass(frozen=True)
class ProfileSummary:
    """The member's written summary: only the sentences whose every claim still matches tonight's facts.
    basis says who checked it (Craig, Dec 15, 2026: "I write it, nightly checks it")."""

    written_on: date
    basis: Literal["two AI reads agreed"]
    sentences: tuple[ProfileSentence, ...]


@dataclass(frozen=True)
class ProfileLeftRight:
    """Where the member's roll call votes place them from left (-1) to right (+1): Voteview's DW-NOMINATE first
    dimension, from the newest Congress it scored them in, in their current chamber (summaries v2, part 2)."""

    score: float
    congress: int
    chamber: Literal["House", "Senate"]
    party: Literal["DEM", "REP", "OTHER"]  # Voteview's party for the member that Congress
    party_middle: float | None  # the median score of the member's party in that chamber and Congress
    party_low: float | None  # the party's 10th percentile: with party_high, where most of the party sits
    party_high: float | None  # the party's 90th percentile


@dataclass(frozen=True)
class ProfilePacMoney:
    """One PAC that calls itself pro-Israel: what the member kept from it, earmarks included, and what it spent
    for them or against their strongest opponent. source_url is the page where the PAC says so in its own words."""

    key: str
    name: str
    source_url: str
    kept_cents: int
    helped_cents: int
    against_cents: int  # spent against the member or for their strongest opponent, and gifts kept by that opponent


@dataclass(frozen=True)
class ProfileProIsrael:
    """The pro-Israel PACs box, in the window the member's Clean mark reads: each PAC that gave or spent, and
    AIPAC's PAC always, biggest first. PACs are never added together."""

    years: str
    pacs: tuple[ProfilePacMoney, ...]


@dataclass(frozen=True)
class ProfileOutside:
    """Outside spending: money independent groups spent, never given to the member. For = spent for them or against
    their strongest opponent; against = spent against them or for that opponent. The opponent credit uses this cycle's
    general election results, as the Clean rule does. campaign = the window the Clean mark reads; all = every cycle."""

    campaign_for_cents: int
    campaign_against_cents: int
    all_for_cents: int
    all_against_cents: int


@dataclass(frozen=True)
class ProfileCareerGift:
    """One gift from a committee in any race on record: its FEC row, the cycle it was filed in, and its image.
    earmarked marks a donor's gift the committee passed on, as the member's committee filed it."""

    source_id: str
    cycle: int
    contribution_date: date | None
    amount_cents: int
    image_number: str | None
    earmarked: bool


@dataclass(frozen=True)
class ProfileCareerFunder:
    """A committee that gave in any of the member's races, under any of their FEC candidate IDs, refunds netted."""

    committee_id: str
    name: str
    amount_cents: int
    gift_count: int
    first_cycle: int
    last_cycle: int
    gifts: tuple[ProfileCareerGift, ...]


@dataclass(frozen=True)
class ProfileCampaign:
    """One campaign's own summary report for a cycle: contributions from people, committees and parties, and its
    total receipts (loans, transfers and the candidate's own money included). own_cents is what the candidate gave
    their own campaign, kept out of contributions_cents. office is the FEC ID's office."""

    fec_id: str
    office: str | None
    contributions_cents: int
    individual_cents: int
    committee_cents: int
    party_cents: int
    own_cents: int
    total_receipts_cents: int | None
    coverage_end_date: date | None


@dataclass(frozen=True)
class ProfileRace:
    """One bar of the race strip: a two-year cycle and every campaign the member reported in it."""

    cycle: int
    contributions_cents: int
    campaigns: tuple[ProfileCampaign, ...]


@dataclass(frozen=True)
class ProfileAllCycles:
    """The all-cycles side of the money switch (Craig, Dec 16, 2026: "Switch plus race bars"): contributions in
    every race on record, as each campaign reported them, and the committees that gave across them, biggest first.
    funder_count counts them all; funders holds the biggest."""

    contributions_cents: int | None
    first_cycle: int | None
    last_cycle: int | None
    races: tuple[ProfileRace, ...]
    funder_count: int
    funders: tuple[ProfileCareerFunder, ...]


@dataclass(frozen=True)
class ProfileScreen:
    """One member's profile (docs/superpowers/specs/2026-12-15-member-profile-design.md, slice 1): who funds them,
    biggest first, with their votes on the bills each funder lobbied on, beside the challenger. challenger is null
    until one files; other_challengers counts the rest who filed."""

    schema: Literal["profile/1"]
    candidate_id: str
    display_name: str | None
    party: str | None
    state: str
    district: str | None
    bioguide_id: str | None  # names the member's public-domain portrait (unitedstates/images)
    chamber_since: int | None  # the year their first term in their current chamber began
    is_incumbent: bool
    filed_thru: date | None
    lobbying_retrieved_on: date | None
    challenger: ProfileChallenger | None
    other_challengers: int
    funders: tuple[ProfileFunder, ...]
    summary: ProfileSummary | None
    left_right: ProfileLeftRight | None
    pro_israel: ProfileProIsrael | None
    outside: ProfileOutside | None
    all_cycles: ProfileAllCycles | None


SCREENS: dict[str, type] = {
    "member_screens": MemberScreen,
    "ledger_pages": LedgerPage,
    "donor_screens": DonorScreen,
    "story_screen": StoryScreen,
    "preview_screen": PreviewScreen,
    "votes_screen": VotesScreen,
    "explore_screen": ExploreScreen,
    "donor_index": DonorIndexScreen,
    "review_screen": ReviewScreen,
    "ask_samples": AskSamplesScreen,
    "roll_calls_screen": RollCallsScreen,
    "member_votes_screens": MemberVotesScreen,
    "verdict_screen": VerdictScreen,
    "upcoming_screen": UpcomingScreen,
    "profile_screens": ProfileScreen,
    # Not a dbt model: explainers.publish_screen writes its Parquet after the nightly's
    # collect step, because the dbt build runs before any rendering exists to publish.
    "explainers_screen": ExplainersScreen,
}
