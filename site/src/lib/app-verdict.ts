// Door 2's result (SPEC.md, Door 2, "Match score"): the visitor's ratings set against one member's votes on the same
// bills. The percent rests only on the visitor's own ratings; money never moves it. Pure builders.

import type { Rating, Ratings } from './app-swipe';
import { money } from './format';
import { evidenceLink } from './app-evidence';
import { escapeHtml } from './member-receipt';
import { renderStamp } from './verdict-stamp';
import { partyDot } from './party-dot';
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

function title(card: SwipeCard): string {
  return card.card_kind === 'amendment' ? `Amendment to ${card.short_title ?? card.title}` : card.short_title ?? card.title;
}

function reasonRow(reason: Reason, who: string, candidateId: string): string {
  const said = reason.match === null ? '' : reason.match ? ' · matches you' : ' · does not match you';
  const how = reason.position === null ? `${escapeHtml(who)} had no vote on it` : `${escapeHtml(who)} ${VOTED[reason.position]}`;
  return `<div class="lr"><div class="ln"><a class="lnk" href="${escapeHtml(evidenceLink(reason.card, candidateId))}">${escapeHtml(title(reason.card))} ›</a></div>` +
    `<div class="xs mut">${RATED[reason.rating]} · ${how}${said}</div></div>`;
}

export function renderPicker(): string {
  return '<div class="kick">Your member</div><label class="sm" for="member-search">Type your House member\'s or a senator\'s name</label>' +
    '<input id="member-search" type="search" autocomplete="off" class="field"><div id="member-choices"></div>';
}

export function renderChoices(choices: Pick[], text: string): string {
  if (text.trim().length < 2) return '';
  if (choices.length === 0) return '<p class="sm mut">No member by that name in this Congress.</p>';
  return choices.map((pick) =>
    `<button type="button" class="rate" data-member="${escapeHtml(pick.candidate_id)}">${partyDot(pick.party)}${escapeHtml(pick.name)}` +
      ` · ${pick.chamber === 'H' ? 'House' : 'Senate'} ${escapeHtml(pick.seat)}${pick.party === null ? '' : `, ${escapeHtml(pick.party)}`}</button>`,
  ).join('');
}

const MARKS: Record<string, string> = {
  clean: 'Clean this term: no corporate PAC or AIPAC money kept',
  not_clean: 'Not Clean this term: kept corporate PAC or AIPAC money',
};

// One line on the member's money, from the marks and AIPAC gifts already published; the tier rungs wait on SPEC question 8.
export function moneyLine(pick: Pick): string {
  const parts = [MARKS[pick.mark ?? '']];
  if (pick.aipac_cents !== null && pick.aipac_cents > 0) parts.push(`AIPAC's PAC gave ${money(pick.aipac_cents)} this cycle`);
  return parts.filter((part): part is string => part !== undefined).join(' · ');
}

export function renderResult(pick: Pick, reasons: Reason[]): string {
  const score = scoreOf(reasons);
  const where = `${pick.chamber === 'H' ? 'House' : 'Senate'} ${escapeHtml(pick.seat)}`;
  const moneyText = moneyLine(pick);
  return '<div class="slip"><div class="rcpt">' +
    '<div class="rh">THE RECEIPTS</div>' +
    `<div class="ln xs mut"><span>YOUR VERDICT</span><span>${where}</span></div>` +
    `<div class="who">${partyDot(pick.party)}${escapeHtml(pick.name)}</div>` +
    `<div class="xs mut">${pick.party === null ? '' : `${escapeHtml(pick.party)} · `}${where}</div>` +
    `${renderStamp(score.percent, score.counted)}<hr>` +
    `${moneyText === '' ? '' : `<p class="sm">${escapeHtml(moneyText)}</p>`}` +
    `${reasons.map((reason) => reasonRow(reason, pick.name, pick.candidate_id)).join('')}` +
    '<div class="barcode" aria-hidden="true"></div></div></div>' +
    (score.percent === null ? '' : '<p><button type="button" class="btn full" id="share-receipt">Share my receipt</button></p>') +
    '<p class="sm"><button type="button" class="lnk" id="member-change">Pick a different member</button> · ' +
    `<a class="lnk" href="/receipts/app/member?id=${encodeURIComponent(pick.candidate_id)}">Their full record ›</a></p>`;
}
