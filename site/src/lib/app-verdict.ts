// Door 2's result (SPEC.md, Door 2, "Match score"): the visitor's ratings set against one member's votes on the same
// bills, blended with the member's funding score by the visitor's dials (VERDICT.md). Pure builders.

import { cardTitle } from './bill-title';
import { explainerShortLine, type AmendmentExplainerEntries, type ExplainerEntries, type Rating, type Ratings } from './app-swipe';
import { evidenceLink } from './app-evidence';
import { escapeHtml, shortDate } from './member-receipt';
import { asIssue, MONEY_LABELS, renderDials, type Dials } from './verdict-dials';
import { verdict, type Issue, type ScoredVote, type VerdictResult } from './verdict-score';
import { renderStamp, verdictOf } from './verdict-stamp';
import { moneyFigures, renderWhy, type Tally } from './verdict-why';
import { partyDot } from './party-dot';
import { districtId } from './zip-lookup';
import type { MemberFundingScore, MemberVotesScreen, ProceduralVoteLine, SwipeCard } from './screens.generated';
import type { Dot } from './story';

export const MEMBER_KEY = 'receipts.member.v1';
export const MAX_CHOICES = 8;

export interface Pick {
  candidate_id: string;
  name: string;
  seat: string;
  chamber: 'H' | 'S';
  party: string | null;
}

export type Position = 'yes' | 'no' | 'present' | 'not_voting';

export interface Reason {
  card: SwipeCard;
  rating: Rating;
  position: Position | null;
  match: boolean | null; // null: skipped, or the member has no yes or no vote on it
}

// One procedural vote on a bill the visitor supported or opposed. match is null for the two kinds that are shown and not
// scored: the Senate majority leader's no on a failed cloture vote (Craig, Dec 22, 2026), and a vote to kill an amendment,
// which takes no side on the bill (Craig, Dec 23, 2026).
export interface Gate {
  card: SwipeCard;
  vote: ProceduralVoteLine;
  match: boolean | null;
}

export interface Scorecard {
  reasons: Reason[];
  gates: Gate[];
  funding: MemberFundingScore | null;
  dials: Dials;
  result: VerdictResult;
}

// Seats with a sworn member the visitor can pick, by name, House and Senate alike.
export function pickable(dots: Dot[]): Pick[] {
  return dots.flatMap((dot) =>
    dot.seat.candidate_id !== null && dot.seat.name !== null
      ? [{
          candidate_id: dot.seat.candidate_id, name: dot.seat.name, seat: dot.seat.seat, chamber: dot.chamber,
          party: dot.seat.party,
        }]
      : [],
  );
}

export function findPicks(picks: Pick[], text: string): Pick[] {
  const needle = text.trim().toLowerCase();
  if (needle.length < 2) return [];
  return picks.filter((pick) => pick.name.toLowerCase().includes(needle)).slice(0, MAX_CHOICES);
}

// The picks a ZIP's districts name: the House member for each district, in district order, then the
// senators of the states those districts sit in. A senator's seat is the state itself (or state-led).
export function picksForDistricts(picks: Pick[], districts: string[]): Pick[] {
  const house = districts.flatMap((district) =>
    picks.filter((pick) => pick.chamber === 'H' && districtId(pick.seat) === districtId(district)));
  const states = new Set(districts.map((district) => district.slice(0, 2)));
  const senators = picks.filter((pick) => pick.chamber === 'S' && states.has(pick.seat.slice(0, 2)));
  return [...house, ...senators];
}

// The member's position on the card's counted vote in their own chamber; null when the bill had none there.
export function positionOn(card: SwipeCard, votes: MemberVotesScreen, chamber: 'H' | 'S'): Position | null {
  const roll = card.rolls.find((item) => item.chamber === chamber);
  const vote = roll === undefined ? undefined : votes.votes.find((line) => line.roll === roll.roll);
  return vote === undefined ? null : (vote.position as Position);
}

function matches(rating: Rating, position: Position | null): boolean | null {
  if (rating === 'skip' || (position !== 'yes' && position !== 'no')) return null;
  return (rating === 'support') === (position === 'yes');
}

export function reasonsFor(cards: SwipeCard[], ratings: Ratings, votes: MemberVotesScreen, chamber: 'H' | 'S'): Reason[] {
  return cards.flatMap((card) => {
    const rating = ratings[card.card_key];
    if (rating === undefined) return [];
    const position = positionOn(card, votes, chamber);
    return [{ card, rating, position, match: matches(rating, position) }];
  });
}

// A file published before the verdict's fields has no procedural list; those votes are then left out, not guessed.
export function gatesFor(cards: SwipeCard[], ratings: Ratings, votes: MemberVotesScreen): Gate[] {
  return cards.flatMap((card) => {
    const rating = ratings[card.card_key];
    if (card.card_kind !== 'bill' || rating === undefined || rating === 'skip') return [];
    return (votes.procedural ?? []).filter((vote) => vote.bill_key === card.bill_key)
      .map((vote) => ({ card, vote, match: vote.leader_no || vote.side === 'none' ? null : (rating === 'support') === (vote.side === 'for') }));
  });
}

export function scorecard(cards: SwipeCard[], ratings: Ratings, votes: MemberVotesScreen, chamber: 'H' | 'S', dials: Dials): Scorecard {
  const reasons = reasonsFor(cards, ratings, votes, chamber);
  const gates = gatesFor(cards, ratings, votes);
  const funding = votes.funding ?? null;
  const scored: ScoredVote[] = [
    ...reasons.flatMap((reason) => reason.match === null
      ? [] : [{ procedural: false, weight: 1, match: reason.match, issue: asIssue(reason.card.issue) }]),
    ...gates.flatMap((gate) => gate.match === null
      ? [] : [{ procedural: true, weight: gate.vote.weight, match: gate.match, issue: asIssue(gate.card.issue) }]),
  ];
  return { reasons, gates, funding, dials, result: verdict(scored, funding?.score ?? null, dials.money, dials.issues) };
}

function tally(items: { match: boolean | null }[]): Tally {
  return { matches: items.filter((item) => item.match === true).length, counted: items.filter((item) => item.match !== null).length };
}

export function whyOf(card: Scorecard, idPrefix: string): string {
  return renderWhy({ verdict: verdictOf(card.result.stamp), final: tally(card.reasons), procedural: tally(card.gates), funding: card.funding }, idPrefix);
}

const RATED: Record<Rating, string> = { support: 'You supported', oppose: 'You opposed', skip: 'You skipped' };
const VOTED: Record<Position, string> = { yes: 'voted yes', no: 'voted no', present: 'voted present', not_voting: 'did not vote' };

function reasonRow(reason: Reason, who: string, candidateId: string, entries: ExplainerEntries | null, amendments: AmendmentExplainerEntries | null = null): string {
  const said = reason.match === null ? '' : reason.match ? ' · matches you' : ' · does not match you';
  const how = reason.position === null ? `${escapeHtml(who)} had no vote on it` : `${escapeHtml(who)} ${VOTED[reason.position]}`;
  return `<div class="lr"><div class="ln"><a class="lnk" href="${escapeHtml(evidenceLink(reason.card, candidateId))}">${escapeHtml(cardTitle(reason.card, entries === null ? undefined : entries[reason.card.bill_key]))} ›</a></div>` +
    `${explainerShortLine(reason.card, entries, amendments)}` +
    `<div class="xs mut">${RATED[reason.rating]} · ${how}${said}</div></div>`;
}

// The member step shown before the first card (rater redesign, Craig, Dec 21, 2026): name search or a
// ZIP, and a way to skip it and pick later.
export function renderMemberStep(): string {
  return '<div class="kick">First, who are we scoring?</div>' +
    '<p class="sm">Pick your member first and your match builds as you rate. Or skip this and pick later.</p>' +
    '<label class="sm" for="member-search">Type your House member\'s or a senator\'s name</label>' +
    '<input id="member-search" type="search" autocomplete="off" class="field">' +
    '<label class="sm" for="member-zip">Or your ZIP code</label>' +
    '<input id="member-zip" type="text" inputmode="numeric" autocomplete="postal-code" class="field">' +
    '<div id="member-choices" aria-live="polite"></div>' +
    '<p><button type="button" class="lnk" id="member-skip">Skip for now</button></p>';
}

export function renderPicker(): string {
  return '<div class="kick">Your member</div><label class="sm" for="member-search">Type your House member\'s or a senator\'s name</label>' +
    '<input id="member-search" type="search" autocomplete="off" class="field"><div id="member-choices"></div>';
}

export function renderChoices(choices: Pick[], text: string, emptyText = 'No member by that name in this Congress.'): string {
  if (text.trim().length < 2) return '';
  if (choices.length === 0) return `<p class="sm mut">${escapeHtml(emptyText)}</p>`;
  return choices.map((pick) =>
    `<button type="button" class="rate" data-member="${escapeHtml(pick.candidate_id)}">${partyDot(pick.party)}${escapeHtml(pick.name)}` +
      ` · ${pick.chamber === 'H' ? 'House' : 'Senate'} ${escapeHtml(pick.seat)}${pick.party === null ? '' : `, ${escapeHtml(pick.party)}`}</button>`,
  ).join('');
}

const GATES: Record<string, string> = {
  cloture_passage: 'Whether to end debate on the bill',
  cloture_proceed: 'Whether to start debate on the bill',
  table_bill: 'Whether to kill the bill without a final vote',
  table_amendment: 'Whether to kill an amendment to the bill',
  recommit: 'Whether to send the bill back to committee',
  rule: 'The rules for debating the bill',
  previous_question: 'Whether to move ahead on the debate rules',
};

// The record gives no reason for a vote, so the note says what leaders often do, never why this one was cast.
const LEADER_NOTE = 'As majority leader, they may have voted no to keep the bill alive. Only someone on the winning side can ask for a new vote, ' +
  'so leaders often do this on bills they support.';

const AMENDMENT_NOTE = 'An amendment can help a bill or hurt it, so a vote to kill one does not show which side of the bill they were on.';

function gateRow(gate: Gate, entries: ExplainerEntries | null): string {
  const { vote, card } = gate;
  const source = vote.source_url.startsWith('https://')
    ? ` · <a class="lnk" href="${escapeHtml(vote.source_url)}" rel="noopener">the roll call ›</a>` : '';
  const onAmendment = vote.side === 'none';
  const said = onAmendment ? `voted ${escapeHtml(vote.position)}` : `${vote.side === 'for' ? 'for' : 'against'} the bill`;
  const named = onAmendment && vote.title !== null ? `${escapeHtml(vote.title)} · ` : '';
  return `<div class="lr"><div><b>${escapeHtml(cardTitle(card, entries === null ? undefined : entries[card.bill_key]))}</b></div>` +
    `<div class="xs">${escapeHtml(GATES[vote.kind] ?? vote.question)}: ${said} · ${gate.match === null ? 'not scored' : gate.match ? 'matches you' : 'does not match you'}</div>` +
    `<div class="xs mut">${named}${escapeHtml(shortDate(vote.vote_date))} · ${escapeHtml(vote.result)}${gate.match === null ? '' : ` · counts ${vote.weight} of a final vote`}${source}</div>` +
    `${gate.match === null ? `<div class="xs">${onAmendment ? AMENDMENT_NOTE : LEADER_NOTE}</div>` : ''}</div>`;
}

const percent = (share: number) => `${Math.round(share * 100)}%`;

function factor(name: string, score: number | null, weight: number, body: string): string {
  const shown = score === null ? 'no score' : `${score}, weighted ${percent(weight)}`;
  return `<details class="factor" data-factor="${name}"><summary><span>${name}</span><span>${shown}</span></summary>${body}</details>`;
}

function votesBody(card: Scorecard, entries: ExplainerEntries | null): string {
  const { votes } = card.result;
  const line = (label: string, score: number | null, share: number) =>
    `<div class="ln"><span>${label}</span><span>${score === null ? 'none' : `${score}, ${percent(share)} of votes`}</span></div>`;
  const stamp = card.result.limited
    ? '<p class="xs">The procedural votes would have moved the stamp further. They can move it one level at most.</p>'
    : card.result.moved ? '<p class="xs">The procedural votes moved the stamp by one level.</p>' : '';
  const gates = card.gates.length === 0 ? '' :
    `<div class="kick">Procedural votes</div>${card.gates.map((gate) => gateRow(gate, entries)).join('')}` +
    '<p class="xs mut">We do not check whether a bill\'s text was changed after a procedural vote.</p>';
  return line('Final votes', votes.passage, 1 - votes.proceduralShare) + line('Procedural votes', votes.procedural, votes.proceduralShare) + stamp + gates;
}

function fundingBody(funding: MemberFundingScore | null): string {
  if (funding === null) return '<p class="xs">There is no funding score on file for this member, so votes alone decide.</p>';
  const why = funding.reason === 'no_countable_money'
    ? '<p class="xs">Their campaign reported no money this score can count, so votes alone decide.</p>'
    : '<p class="xs">100, minus the share of their money that came from corporate PACs or AIPAC.</p>';
  return `${why}${moneyFigures(funding)}`;
}

// The factor lines with the weights printed on them. A factor with no score drops out and the other carries it all.
export function renderFactors(card: Scorecard, entries: ExplainerEntries | null = null): string {
  const { votes, moneyWeight } = card.result;
  const funding = card.funding?.score ?? null;
  const moneyShare = funding === null ? 0 : votes.score === null && moneyWeight > 0 ? 1 : moneyWeight;
  return '<div class="factors">' +
    factor('Votes', votes.score, 1 - moneyShare, votesBody(card, entries)) +
    factor('Funding', funding, moneyShare, fundingBody(card.funding)) +
    '<div class="ln mut"><span>Promises</span><span>not scored yet</span></div>' +
    '<div class="ln mut"><span>Conduct</span><span>not scored yet</span></div>' +
    `<div class="xs mut">Money dial: ${escapeHtml(MONEY_LABELS[card.dials.money])}</div></div>`;
}

// The slip alone, redrawn as the visitor turns a dial.
export function renderSlip(pick: Pick, card: Scorecard, entries: ExplainerEntries | null = null, amendments: AmendmentExplainerEntries | null = null): string {
  const where = `${pick.chamber === 'H' ? 'House' : 'Senate'} ${escapeHtml(pick.seat)}`;
  return '<div class="slip"><div class="rcpt">' +
    '<div class="rh">THE RECEIPTS</div>' +
    `<div class="ln xs mut"><span>YOUR VERDICT</span><span>${where}</span></div>` +
    `<div class="who">${partyDot(pick.party)}${escapeHtml(pick.name)}</div>` +
    `<div class="xs mut">${pick.party === null ? '' : `${escapeHtml(pick.party)} · `}${where}</div>` +
    `${renderStamp(card.result.score, card.result.stamp)}${whyOf(card, 'why')}<hr>${renderFactors(card, entries)}<hr>` +
    `<details class="factor" data-factor="Bills"><summary><span>Bills you rated</span><span>${card.reasons.length}</span></summary>` +
    `${card.reasons.map((reason) => reasonRow(reason, pick.name, pick.candidate_id, entries, amendments)).join('')}</details>` +
    '<div class="barcode" aria-hidden="true"></div></div></div>';
}

export function ratedPerIssue(card: Scorecard): Record<Issue, number> {
  const rated: Record<Issue, number> = { health: 0, guns: 0, immigration: 0, economy: 0, democracy: 0 };
  for (const reason of card.reasons) {
    const issue = asIssue(reason.card.issue);
    if (issue !== null && reason.rating !== 'skip') rated[issue] += 1;
  }
  return rated;
}

export function renderResult(pick: Pick, card: Scorecard, entries: ExplainerEntries | null = null, amendments: AmendmentExplainerEntries | null = null): string {
  return `<div id="verdict-slip">${renderSlip(pick, card, entries, amendments)}</div>` +
    renderDials(card.dials, ratedPerIssue(card)) +
    `<p id="share-box"${card.result.score === null ? ' hidden' : ''}><button type="button" class="btn full" id="share-receipt">Share my receipt</button></p>` +
    '<p class="sm"><button type="button" class="lnk" id="member-change">Pick a different member</button> · ' +
    `<a class="lnk" href="/receipts/app/profile?id=${encodeURIComponent(pick.candidate_id)}">Their full record ›</a></p>`;
}
