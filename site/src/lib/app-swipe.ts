// Door 2's rating cards (SPEC.md, Door 2; votes plan choice 6): the ranked swipe bills one card at a time, five to start,
// then "Keep swiping" walks further down the same list. Ratings live in the visitor's browser, keyed by card, so a
// returning visitor keeps theirs and a new nightly list never makes a saved rating stale. Pure builders.

import { escapeHtml } from './member-receipt';
import type { SwipeCard, SwipeFunder } from './screens.generated';

export const FIRST_ROUND = 5;
export const STORAGE_KEY = 'receipts.ratings.v1';

export type Rating = 'support' | 'oppose' | 'skip';
export type Ratings = Record<string, Rating>;

const CHOICES: { rating: Rating; label: string }[] = [
  { rating: 'support', label: 'Support' },
  { rating: 'oppose', label: 'Oppose' },
  { rating: 'skip', label: 'Skip' },
];
export const RATING_LABELS: Record<Rating, string> = { support: 'Support', oppose: 'Oppose', skip: 'Skipped' };
const SHOWN_FUNDERS = 3;

export function readRatings(stored: string | null): Ratings {
  if (stored === null) return {};
  try {
    const parsed: unknown = JSON.parse(stored);
    if (typeof parsed !== 'object' || parsed === null) return {};
    const ratings: Ratings = {};
    for (const [key, value] of Object.entries(parsed)) {
      if (value === 'support' || value === 'oppose' || value === 'skip') ratings[key] = value;
    }
    return ratings;
  } catch {
    return {};
  }
}

// The first card without a rating, in the rule's order; null when every card has one.
export function nextCard(cards: SwipeCard[], ratings: Ratings): SwipeCard | null {
  return cards.find((card) => ratings[card.card_key] === undefined) ?? null;
}

export function ratedCount(cards: SwipeCard[], ratings: Ratings): number {
  return cards.filter((card) => ratings[card.card_key] !== undefined).length;
}

function funderNames(funders: SwipeFunder[]): string {
  const names = funders.map((funder) => funder.client_name);
  const shown = names.slice(0, SHOWN_FUNDERS).map(escapeHtml).join(', ');
  return names.length > SHOWN_FUNDERS ? `${shown} and ${names.length - SHOWN_FUNDERS} more` : shown;
}

function title(card: SwipeCard): string {
  return card.card_kind === 'amendment' ? `Amendment to ${card.short_title ?? card.title}` : card.short_title ?? card.title;
}

// What it does, in the Congressional Research Service's own words, credited; never blank (votes plan choice 10).
function whatItDoes(card: SwipeCard): string {
  if (card.card_kind === 'amendment' && card.amendment_purpose !== null) return escapeHtml(card.amendment_purpose);
  if (card.summary_first_sentence === null) return '<span class="mut">No summary yet.</span>';
  return `${escapeHtml(card.summary_first_sentence)} <span class="xs mut">Summary by the Congressional Research Service.</span>`;
}

function billLink(card: SwipeCard): string {
  return card.congressgov_url.startsWith('https://')
    ? `<a class="lnk" href="${escapeHtml(card.congressgov_url)}" rel="noopener">Read the bill on Congress.gov ›</a>`
    : '';
}

export function renderCard(card: SwipeCard, position: number, total: number): string {
  const buttons = CHOICES.map(
    (choice) => `<button type="button" class="rate ${choice.rating}" data-rate="${choice.rating}">${choice.label}</button>`,
  ).join('');
  return `<article class="swipe-card" data-card="${escapeHtml(card.card_key)}">` +
    `<div class="kick">Bill ${position} of ${total}</div>` +
    `<h2>${escapeHtml(title(card))}</h2><p>${whatItDoes(card)}</p>` +
    `<p class="sm mut">${escapeHtml(card.reason)}. Funders who lobbied on it: ${funderNames(card.funders)}. ` +
    'A filing shows who lobbied, not which side they took.</p>' +
    `<p class="sm">${billLink(card)}</p><div class="rates">${buttons}</div>` +
    '<span class="inkst for" data-stamp="support" aria-hidden="true">FOR</span>' +
    '<span class="inkst against" data-stamp="oppose" aria-hidden="true">AGAINST</span>' +
    '<span class="inkst skip" data-stamp="skip" aria-hidden="true">SKIP</span></article>';
}

// After a round: what the visitor chose, and "Keep swiping" while the list has more.
export function renderRound(cards: SwipeCard[], ratings: Ratings): string {
  const rows = cards
    .filter((card) => ratings[card.card_key] !== undefined)
    .map(
      (card) => `<div class="lr"><div class="ln"><span>${escapeHtml(title(card))}</span>` +
        `<span>${RATING_LABELS[ratings[card.card_key]]}</span></div></div>`,
    )
    .join('');
  const more = nextCard(cards, ratings) === null
    ? '<p class="sm mut">That is every bill on the list for now.</p>'
    : '<button type="button" class="rate" id="swipe-more">Keep swiping</button>';
  return `<div class="kick">Your ratings</div>${rows}${more}` +
    '<p class="sm mut">Pick your member below to see how they voted on the bills you rated.</p>';
}

export const EMPTY =
  'The bills to rate fill in once the lobbying filings and votes are published. Check back after the next nightly run.';
