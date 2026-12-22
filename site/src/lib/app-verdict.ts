// Door 2's result (SPEC.md, Door 2, "Match score"): the visitor's ratings set against one member's votes on the same
// bills. The percent rests only on the visitor's own ratings; money never moves it. Pure builders.

import { cardTitle } from './bill-title';
import { explainerShortLine, type AmendmentExplainerEntries, type ExplainerEntries, type Rating, type Ratings } from './app-swipe';
import { evidenceLink } from './app-evidence';
import { escapeHtml } from './member-receipt';
import { renderStamp, verdictOf } from './verdict-stamp';
import { renderWhy } from './verdict-why';
import { partyDot } from './party-dot';
import { districtId } from './zip-lookup';
import type { MemberVotesScreen, SwipeCard } from './screens.generated';
import type { Dot } from './story';

export const MEMBER_KEY = 'receipts.member.v1';
export const MAX_CHOICES = 8;

export interface Pick {
  candidate_id: string;
  name: string;
  seat: string;
  chamber: 'H' | 'S';
  party: string | null;
  mark: string | null; // this term's Clean mark from the story file
  aipac_cents: number | null; // AIPAC's PAC money this cycle; null when explore.json did not load
}

export type Position = 'yes' | 'no' | 'present' | 'not_voting';

export interface Reason {
  card: SwipeCard;
  rating: Rating;
  position: Position | null;
  match: boolean | null; // null: skipped, or the member has no yes or no vote on it
}

export interface Score {
  matches: number;
  counted: number;
  percent: number | null;
}

function aipacCents(dot: Dot): number | null {
  if (dot.money === null) return null;
  return dot.money.blocs.filter((line) => line.bloc === 'aipac').reduce((sum, line) => sum + line.amount_cents, 0);
}

// Seats with a sworn member the visitor can pick, by name, House and Senate alike.
export function pickable(dots: Dot[]): Pick[] {
  return dots.flatMap((dot) =>
    dot.seat.candidate_id !== null && dot.seat.name !== null
      ? [{
          candidate_id: dot.seat.candidate_id, name: dot.seat.name, seat: dot.seat.seat, chamber: dot.chamber,
          party: dot.seat.party, mark: dot.seat.current_mark, aipac_cents: aipacCents(dot),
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

export function scoreOf(reasons: Reason[]): Score {
  const counted = reasons.filter((reason) => reason.match !== null);
  const won = counted.filter((reason) => reason.match === true).length;
  return { matches: won, counted: counted.length, percent: counted.length === 0 ? null : Math.round((won / counted.length) * 100) };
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

export function renderResult(pick: Pick, reasons: Reason[], entries: ExplainerEntries | null = null, amendments: AmendmentExplainerEntries | null = null): string {
  const score = scoreOf(reasons);
  const where = `${pick.chamber === 'H' ? 'House' : 'Senate'} ${escapeHtml(pick.seat)}`;
  return '<div class="slip"><div class="rcpt">' +
    '<div class="rh">THE RECEIPTS</div>' +
    `<div class="ln xs mut"><span>YOUR VERDICT</span><span>${where}</span></div>` +
    `<div class="who">${partyDot(pick.party)}${escapeHtml(pick.name)}</div>` +
    `<div class="xs mut">${pick.party === null ? '' : `${escapeHtml(pick.party)} · `}${where}</div>` +
    `${renderStamp(score.percent, score.counted)}` +
    `${renderWhy({ verdict: verdictOf(score.percent), mark: pick.mark, aipac_cents: pick.aipac_cents }, 'why')}<hr>` +
    `${reasons.map((reason) => reasonRow(reason, pick.name, pick.candidate_id, entries, amendments)).join('')}` +
    '<div class="barcode" aria-hidden="true"></div></div></div>' +
    (score.percent === null ? '' : '<p><button type="button" class="btn full" id="share-receipt">Share my receipt</button></p>') +
    '<p class="sm"><button type="button" class="lnk" id="member-change">Pick a different member</button> · ' +
    `<a class="lnk" href="/receipts/app/profile?id=${encodeURIComponent(pick.candidate_id)}">Their full record ›</a></p>`;
}
