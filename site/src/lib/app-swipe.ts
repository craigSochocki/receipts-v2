// Door 2's rating cards (SPEC.md, Door 2; votes plan choice 6): the ranked swipe bills one card at a time, in one
// continuous flow. Ratings live in the visitor's browser, keyed by card, so a returning visitor keeps theirs and
// a new nightly list never makes a saved rating stale. Pure builders.

import { billName, cardTitle, headlineOf, mechanismKick, questionOf } from './bill-title';
import { escapeHtml } from './member-receipt';
import type { ExplainersScreen, MassiveExplainer, PublishedAmendmentExplainer, PublishedExplainer, SwipeCard, SwipeFunder } from './screens.generated';

export type ExplainerEntries = ExplainersScreen['entries'];
export type AmendmentExplainerEntries = ExplainersScreen['amendment_entries'];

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

// The disclosure names what the rendering was made from (PLAIN_ENGLISH.md: the card labels its source);
// the CRS case reads as the locked short form (Craig, Dec 20, 2026).
function disclosure(entry: PublishedExplainer | PublishedAmendmentExplainer): string {
  if (entry.source === 'CRS summary') return 'Plain-English rendering of the official summary.';
  const source = escapeHtml(entry.source);
  // A label that carries its own article ("the amendment's official purpose") keeps it;
  // the bill labels ("bill text") take the disclosure's.
  return source.startsWith('the ')
    ? `Plain-English rendering of ${source}.`
    : `Plain-English rendering of the ${source}.`;
}

function amendmentEntryOf(
  card: SwipeCard, amendments: AmendmentExplainerEntries | null,
): AmendmentExplainerEntries[string] | undefined {
  if (amendments === null || card.card_kind !== 'amendment' || card.amendment_key === null) return undefined;
  return amendments[card.amendment_key];
}

// An amendment card's own plain-English block: what the amendment changes, from the amendment's
// official description or purpose (PLAIN_ENGLISH.md). On an amendment card it is the card's one
// text layer — the vote being rated is the amendment's — and the official text it renders moves
// to the full record, the way a bill rendering's summary does.
// No flag button: the review queue is bill-keyed, and an amendment rendering is not the bill's
// rendering — flagging it as the bill's would file it against the wrong source.
function amendmentBlock(entry: PublishedAmendmentExplainer): string {
  return '<div class="plain"><div class="kick">In plain English — what the amendment changes</div>' +
    `<p>${escapeHtml(entry.plain_english)}</p>` +
    `<p class="xs mut disc">${disclosure(entry)}</p></div>`;
}

// A massive bill's main pieces, as a list between the intro sentence and the
// if-it-passes line (PLAIN_ENGLISH.md: one intro sentence, then the main pieces).
// An ordinary rendering has no pieces and renders nothing here.
function piecesList(entry: PublishedExplainer | MassiveExplainer): string {
  if (!('main_pieces' in entry) || entry.main_pieces.length === 0) return '';
  return `<ul>${entry.main_pieces.map((piece) => `<li>${escapeHtml(piece)}</li>`).join('')}</ul>`;
}

// The published plain-English block: the card's one text layer when a rendering is published (Craig,
// Dec 20, 2026). The stored if_it_passes carries its own prefix.
function explainerBlock(card: SwipeCard, entries: ExplainerEntries | null): string {
  if (entries === null) return '';
  const entry = entries[card.bill_key];
  if (entry === undefined || entry.status !== 'published') return '';
  // A published rendering can be flagged by a reader (the review-queue speed layer): the button
  // carries only the bill and the hash of the source the rendering was made from; the words
  // themselves are never sent. lib/flag.ts runs Turnstile on tap and posts it. Held entries
  // get no button — there is nothing published to flag.
  const words = `<p>${escapeHtml(entry.plain_english)}</p>${piecesList(entry)}<p>${escapeHtml(entry.if_it_passes)}</p>`;
  const label = `<p class="xs mut disc">${disclosure(entry)}</p>` +
    `<p class="xs"><button type="button" class="lnk" data-flag data-bill="${escapeHtml(card.bill_key)}" ` +
    `data-hash="${escapeHtml(entry.source_hash)}">This rendering looks wrong</button></p>`;
  // Under a question the face is the note alone, and the longer words fold.
  const asked = questionOf(card, entry);
  if (asked !== null) {
    return `<p class="note">${escapeHtml(asked.note)}</p>${label}` +
      `<details class="record"><summary>More on what it does ›</summary>${words}</details>`;
  }
  return `<div class="plain"><div class="kick">In plain English</div>${words}${label}</div>`;
}

function entryOf(card: SwipeCard, entries: ExplainerEntries | null): ExplainerEntries[string] | undefined {
  return entries === null ? undefined : entries[card.bill_key];
}

// The card's one text layer (rater redesign, Craig, Dec 21, 2026): a published rendering when there is
// one; otherwise the official summary itself — with a held note in front of it when the gate held a
// rendering back, since the summary is then the record the visitor judges by. An amendment card's
// layer is its amendment's rendering, held note and official text, on the same terms: the amendment
// is the vote being rated, so its rendering stands ahead of its parent bill's.
function cardText(card: SwipeCard, entries: ExplainerEntries | null, amendments: AmendmentExplainerEntries | null = null): string {
  const amendment = amendmentEntryOf(card, amendments);
  if (amendment !== undefined && amendment.status === 'published') return amendmentBlock(amendment);
  if (amendment !== undefined && amendment.status === 'held') {
    return '<p class="sm mut">In plain English: a plain-English version of this amendment was held for review, ' +
      `so it isn’t shown. The official text here is the record.</p><p>${whatItDoes(card)}</p>`;
  }
  const entry = entryOf(card, entries);
  if (entry !== undefined && entry.status === 'published') return explainerBlock(card, entries);
  if (entry !== undefined && entry.status === 'held') {
    return '<p class="sm mut">In plain English: a plain-English version of this bill was held for review, ' +
      `so it isn’t shown. The official summary here is the record.</p><p>${whatItDoes(card)}</p>`;
  }
  return `<p>${whatItDoes(card)}</p>`;
}

// The full record, one tap down in a details fold: what used to be stacked on the card under the text
// layer. A published card's record holds the official text its rendering replaced — the CRS sentence
// for a bill, the amendment's official text for an amendment — while a held or absent card already
// wears that text as its face, so its record holds only the funders and the bill link.
function fullRecord(card: SwipeCard, entries: ExplainerEntries | null, amendments: AmendmentExplainerEntries | null = null): string {
  const entry = entryOf(card, entries);
  const amendment = amendmentEntryOf(card, amendments);
  const summary = amendment !== undefined && amendment.status === 'published'
    ? `<p>${whatItDoes(card)}</p>`
    : entry !== undefined && entry.status === 'published' && card.card_kind !== 'amendment'
      ? `<p>${whatItDoes(card)}</p>`
      : '';
  // Whenever the face shows anything but the official title — a short title, a
  // rewrite, a consequence headline — the official title itself sits here, so
  // nothing the headline replaced is hidden.
  const official = cardTitle(card, entry) !== card.title
    ? `<p class="sm mut">Official title: ${escapeHtml(card.title)}</p>`
    : '';
  return '<details class="record"><summary>The full record ›</summary>' + summary + official +
    `<p class="sm mut">Funders who lobbied on it: ${funderNames(card.funders)}. ` +
    'A filing shows who lobbied, not which side they took.</p>' +
    `<p class="sm">${billLink(card)}</p></details>`;
}

// The short plain line for the list rows: published renderings only, nothing for held or absent bills.
// An amendment card's line is its amendment's, when one is published — the row rates the amendment vote.
export function explainerShortLine(card: SwipeCard, entries: ExplainerEntries | null, amendments: AmendmentExplainerEntries | null = null): string {
  if (card.card_kind === 'amendment' && card.amendment_key !== null && amendments !== null) {
    const amendment = amendments[card.amendment_key];
    if (amendment !== undefined && amendment.status === 'published') {
      return `<div class="xs mut">${escapeHtml(amendment.short_line)}</div>`;
    }
  }
  if (entries === null) return '';
  const entry = entries[card.bill_key];
  // Under a question the line names the bill: the question already says what it does.
  if (questionOf(card, entry) !== null) return `<div class="xs mut">${escapeHtml(billName(card))}</div>`;
  return entry !== undefined && entry.status === 'published'
    ? `<div class="xs mut">${escapeHtml(entry.short_line)}</div>`
    : '';
}

export function renderCard(card: SwipeCard, position: number, total: number, entries: ExplainerEntries | null = null, amendments: AmendmentExplainerEntries | null = null): string {
  const buttons = CHOICES.map(
    (choice) => `<button type="button" class="rate ${choice.rating}" data-rate="${choice.rating}">${choice.label}</button>`,
  ).join('');
  const entry = entryOf(card, entries);
  // A question card's kick names the bill, and a headline card's carries the mechanism
  // (what the bill formally does); every other card keeps its place in the list.
  const place = `Bill ${position} of ${total}`;
  const kick = questionOf(card, entry) !== null
    ? billName(card)
    : headlineOf(card, entry) !== null ? mechanismKick(card) ?? place : place;
  return `<article class="swipe-card" data-card="${escapeHtml(card.card_key)}">` +
    `<div class="kick">${escapeHtml(kick)}</div>` +
    `<h2>${escapeHtml(cardTitle(card, entry))}</h2>${cardText(card, entries, amendments)}` +
    `<p class="sm mut">${escapeHtml(card.reason)}. Lobbied on by ${funderNames(card.funders)}.</p>` +
    `${fullRecord(card, entries, amendments)}<div class="rates">${buttons}</div>` +
    '<span class="inkst for" data-stamp="support" aria-hidden="true">FOR</span>' +
    '<span class="inkst against" data-stamp="oppose" aria-hidden="true">AGAINST</span>' +
    '<span class="inkst skip" data-stamp="skip" aria-hidden="true">SKIP</span></article>';
}

function ratingRows(
  cards: SwipeCard[], ratings: Ratings, entries: ExplainerEntries | null, amendments: AmendmentExplainerEntries | null = null,
): string {
  return cards
    .filter((card) => ratings[card.card_key] !== undefined)
    .map(
      (card) => `<div class="lr"><div class="ln"><span>${escapeHtml(cardTitle(card, entryOf(card, entries)))}</span>` +
        `<span>${RATING_LABELS[ratings[card.card_key]]}</span></div>${explainerShortLine(card, entries, amendments)}</div>`,
    )
    .join('');
}

// The strip above the card in the continuous flow: how many are rated, how many more unlock the
// verdict (FIRST_ROUND is that threshold now, not a round size), and who is being scored. Once the
// verdict is unlocked it stays one tap away here, and the ratings so far fold underneath.
export function renderProgress(
  cards: SwipeCard[], ratings: Ratings, memberName: string | null, entries: ExplainerEntries | null = null,
  amendments: AmendmentExplainerEntries | null = null,
): string {
  const rated = ratedCount(cards, ratings);
  const left = FIRST_ROUND - rated;
  const score = left > 0
    ? `<span class="sm">${rated} rated · ${left} more to unlock your verdict</span>`
    : '<button type="button" class="rate" id="verdict-ready">Your verdict is ready — see how your member voted</button>';
  const member = memberName === null
    ? '<button type="button" class="lnk" id="member-pick">Pick your member</button>'
    : `<span class="sm">Scoring: ${escapeHtml(memberName)} · <button type="button" class="lnk" id="member-change-chip">Change</button></span>`;
  const soFar = rated === 0
    ? ''
    : `<details class="ratings-so-far"><summary>Your ratings so far (${rated})</summary>${ratingRows(cards, ratings, entries, amendments)}</details>`;
  return `<div class="rater-strip"><div class="row">${score}${member}</div>${soFar}</div>`;
}

// The end of the list: what the visitor chose, with the verdict below it.
export function renderRound(
  cards: SwipeCard[], ratings: Ratings, entries: ExplainerEntries | null = null, amendments: AmendmentExplainerEntries | null = null,
): string {
  return `<div class="kick">Your ratings</div>${ratingRows(cards, ratings, entries, amendments)}` +
    '<p class="sm mut">That is every bill on the list for now.</p>' +
    '<p class="sm mut">See how your member voted on the bills you rated, below.</p>';
}

export const EMPTY =
  'The bills to rate fill in once the lobbying filings and votes are published. Check back after the next nightly run.';
