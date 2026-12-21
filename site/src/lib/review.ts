// HTML for the locked blind review queue: one waiting item at a time, Approve or Reject, and the
// SAVED stamp with its undo. Pure string builders so the tests can read the markup without a browser.

import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { ExplainersScreen, ReviewItem, ReviewScreen } from './screens.generated';

const DASH = '—';
export const UNDO_SECONDS = 10;

const KINDS: Record<string, string> = {
  funder_letter: 'Funder letter',
  poll: 'Poll question',
  ces_item: 'CES roll-call question',
  statement: 'Candidate statement',
  whats_in_it: "What's in it line",
  anti_democracy: 'Anti-democracy vote',
};

const MATCH_TYPES: Record<string, string> = {
  named_the_bill: 'Named the bill',
  on_what_it_does: 'Took a side on what the bill does',
  no_bill_named: 'A promise that names no bill yet',
  no_bill_one_read: 'One AI read only: a promise that names no bill',
};

export type Decision = 'approved' | 'rejected';

// A call saved in D1: enough to match it to the proposal it was made on.
export interface Call {
  item_id: string;
  proposed_bill_key: string;
  proposed_side: string;
  match_type: string;
}

// A saved call counts only for the proposal it was made on, as in rules/models/review: a changed
// proposal waits again.
export function waiting(screen: ReviewScreen, calls: Call[]): ReviewItem[] {
  const decided = new Set(calls.map((call) => [call.item_id, call.proposed_bill_key, call.proposed_side, call.match_type].join('\n')));
  return screen.items.filter(
    (item) => !decided.has([item.item_id, item.bill_key ?? '', item.proposed_side ?? '', item.match_type].join('\n')),
  );
}

function source(item: ReviewItem): string {
  const name = item.source_name ? escapeHtml(item.source_name) : 'Source';
  const link = item.source_url
    ? `<a href="${escapeHtml(item.source_url)}" rel="nofollow noopener">${name}</a>`
    : `${name} (link hidden until the call: it would name the speaker)`;
  return `${link} · said ${shortDate(item.said_on)}`;
}

function bill(item: ReviewItem): string {
  const title = item.bill_title ? `<b>${escapeHtml(item.bill_title)}</b>` : `<b>${DASH}</b>`;
  const key = item.bill_key ? ` (${escapeHtml(item.bill_key)})` : '';
  const summary = item.bill_summary ? `<br />${escapeHtml(item.bill_summary)}` : '';
  return `<p class="review-bill">${title}${key}${summary}</p>`;
}

function proposal(item: ReviewItem): string {
  const side = item.proposed_side ? escapeHtml(item.proposed_side.toUpperCase()) : DASH;
  const matchType = MATCH_TYPES[item.match_type] ?? escapeHtml(item.match_type);
  return `<p class="review-proposal">Proposed: <b>${side}</b> · ${matchType}</p>`;
}

export function renderCard(item: ReviewItem, left: number, filedThru: string | null): string {
  const kind = KINDS[item.item_kind] ?? escapeHtml(item.item_kind);
  return [
    `<p class="receipt-row"><span>Review queue</span><span>${number(left)} waiting</span></p>`,
    '<div class="receipt-rule"></div>',
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<p class="receipt-about">${kind} · proposed ${shortDate(item.proposed_on)}</p>`,
    `<blockquote>${escapeHtml(item.exact_text)}</blockquote>`,
    `<p class="receipt-about">${source(item)}</p>`,
    bill(item),
    proposal(item),
    `<p class="receipt-about">Why the AI matched it: ${escapeHtml(item.reasoning)}</p>`,
    '<label class="review-reason">Your reason (optional)<textarea name="reason" rows="2"></textarea></label>',
    '<div class="review-actions">',
    '<button type="button" class="review-approve" data-decision="approved">Approve</button>',
    '<button type="button" class="review-reject" data-decision="rejected">Reject</button>',
    '</div>',
    '<p class="review-status" role="status"></p>',
    '</article>',
    '<div class="receipt-rule"></div>',
    `<p class="receipt-row"><span>Names and parties hidden</span><span>Proposed thru ${shortDate(filedThru)}</span></p>`,
  ].join('\n');
}

export function renderSaved(decision: Decision, secondsLeft: number): string {
  const word = decision === 'approved' ? 'Approved' : 'Rejected';
  return (
    `<div class="review-saved"><span class="stamp review-stamp ${decision}">Saved</span>` +
    `<p>${word}. It reaches the repo with the next nightly run.</p></div>` +
    '<div class="review-actions">' +
    `<button type="button" data-undo>Undo (${secondsLeft})</button>` +
    '<button type="button" data-next>Next</button>' +
    '</div>'
  );
}

// --- The plain-English queue: the D1 speed layer's items, merged into this page's one list ---
// The items live only in D1 (never in review.json or the seeds); the page is the one queue
// Craig reads. A queue item's decision rides its own row through /api/review/queue, not calls.

export interface QueueItemView {
  item_id: string;
  kind: 'held' | 'correction' | 'flag';
  bill_key: string;
  source_hash: string;
  bill_title: string | null;
  bill_summary: string | null;
  reasoning: string | null;
  rendering: string | null;
  flag_count: number;
  attempt: number;
  status: 'waiting' | 'decided';
  decision: Decision | null;
  decision_reason: string | null;
  first_filed_at: string;
  decided_at: string | null;
  absorbed_night: string | null;
}

export type MergedEntry =
  | { source: 'dbt'; item: ReviewItem }
  | { source: 'queue'; item: QueueItemView; rendering: string | null };

export function isWaiting(entry: MergedEntry): boolean {
  return entry.source === 'dbt' || entry.item.status === 'waiting';
}

// A flag item carries no text: the flagged rendering is the published one, read from the
// snapshot and trusted only while the entry there is the very rendering the item names
// (same source hash). Anything else — absent, held, a newer source — hides the item;
// the nightly's absorb prunes it as superseded.
function flagRendering(item: QueueItemView, entries: ExplainersScreen['entries'] | null): string | null {
  const entry = entries?.[item.bill_key];
  if (!entry || entry.status !== 'published' || entry.source_hash !== item.source_hash) return null;
  return JSON.stringify({
    plain_english: entry.plain_english,
    if_it_passes: entry.if_it_passes,
    short_line: entry.short_line,
  });
}

// One waiting list over both sources, ordered by filed date; each source keeps its own
// order, and the dbt items — pushed first, and the sort is stable — win a tie.
export function mergeQueue(
  screen: ReviewScreen,
  calls: Call[],
  queueItems: QueueItemView[],
  entries: ExplainersScreen['entries'] | null,
): MergedEntry[] {
  const merged: { filed: number; entry: MergedEntry }[] = [];
  for (const item of waiting(screen, calls)) {
    merged.push({ filed: Date.parse(item.proposed_on ?? '') || 0, entry: { source: 'dbt', item } });
  }
  for (const item of queueItems) {
    const rendering = item.kind === 'flag' ? flagRendering(item, entries) : item.rendering;
    if (item.kind === 'flag' && rendering === null) continue;
    merged.push({ filed: Date.parse(item.first_filed_at) || 0, entry: { source: 'queue', item, rendering } });
  }
  merged.sort((a, b) => a.filed - b.filed);
  return merged.map(({ entry }) => entry);
}

// The rendering as its three fields when the stored text parses as one; the raw words
// in a blockquote when it doesn't (a gate failure's answer, kept exactly as it came back).
function renderingBlock(rendering: string | null): string {
  if (rendering === null) return '';
  try {
    const parsed = JSON.parse(rendering) as Record<string, unknown>;
    if (
      typeof parsed.plain_english === 'string' &&
      typeof parsed.if_it_passes === 'string' &&
      typeof parsed.short_line === 'string'
    ) {
      return (
        `<div class="review-rendering"><p>${escapeHtml(parsed.plain_english)}</p>` +
        `<p>${escapeHtml(parsed.if_it_passes)}</p>` +
        `<p class="receipt-about">${escapeHtml(parsed.short_line)}</p></div>`
      );
    }
  } catch {
    // not JSON: the raw words below
  }
  return `<blockquote>${escapeHtml(rendering)}</blockquote>`;
}

function queueBill(item: QueueItemView): string {
  const title = item.bill_title ? `<b>${escapeHtml(item.bill_title)}</b>` : `<b>${DASH}</b>`;
  const summary = item.bill_summary ? `<br />${escapeHtml(item.bill_summary)}` : '';
  return `<p class="review-bill">${title} (${escapeHtml(item.bill_key)})${summary}</p>`;
}

function queueWhy(entry: Extract<MergedEntry, { source: 'queue' }>): string {
  const { item } = entry;
  if (item.kind === 'flag') {
    return (
      `<p class="receipt-about">Flagged by readers · ${number(item.flag_count)} ` +
      `${item.flag_count === 1 ? 'flag' : 'flags'} — the rendering above is the published one they saw.</p>`
    );
  }
  return item.reasoning ? `<p class="receipt-about">${escapeHtml(item.reasoning)}</p>` : '';
}

// What the two buttons do to a queue item, said on the card (design rule R2).
const QUEUE_HINTS: Record<QueueItemView['kind'], string> = {
  held: 'Add a reason to send it back for regeneration. Reject with no reason retires it for this source text.',
  correction: 'Add a reason to send it back for another regeneration. Reject with no reason retires it for this source text.',
  flag: 'Approve, or reject with a reason, sends it back for regeneration. Reject with no reason dismisses the flag.',
};

export function renderQueueCard(entry: Extract<MergedEntry, { source: 'queue' }>, left: number, filedThru: string | null): string {
  const { item } = entry;
  return [
    `<p class="receipt-row"><span>Review queue</span><span>${number(left)} waiting</span></p>`,
    '<div class="receipt-rule"></div>',
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<p class="receipt-about">Plain-English rendering · filed ${shortDate(item.first_filed_at.slice(0, 10))}</p>`,
    renderingBlock(entry.rendering),
    queueWhy(entry),
    queueBill(item),
    `<p class="receipt-about">${QUEUE_HINTS[item.kind]}</p>`,
    '<label class="review-reason">Your reason (optional)<textarea name="reason" rows="2"></textarea></label>',
    '<div class="review-actions">',
    '<button type="button" class="review-approve" data-decision="approved">Approve</button>',
    '<button type="button" class="review-reject" data-decision="rejected">Reject</button>',
    '</div>',
    '<p class="review-status" role="status"></p>',
    '</article>',
    '<div class="receipt-rule"></div>',
    `<p class="receipt-row"><span>Held words stay off the public site</span><span>Proposed thru ${shortDate(filedThru)}</span></p>`,
  ].join('\n');
}

// A queue item Craig already called, still waiting for tonight's absorb: the call can be
// taken back any time before the nightly takes it (design rule R6), so it stays on the list.
export function renderQueueDecided(entry: Extract<MergedEntry, { source: 'queue' }>, left: number, filedThru: string | null): string {
  const { item } = entry;
  const word = item.decision === 'approved' ? 'Approved' : 'Rejected';
  const reason = item.decision_reason ? `: ${escapeHtml(item.decision_reason)}` : '';
  return [
    `<p class="receipt-row"><span>Review queue</span><span>${number(left)} waiting</span></p>`,
    '<div class="receipt-rule"></div>',
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<p class="receipt-about">Plain-English rendering · filed ${shortDate(item.first_filed_at.slice(0, 10))}</p>`,
    renderingBlock(entry.rendering),
    queueWhy(entry),
    queueBill(item),
    `<p class="receipt-about">${word}${reason}. It applies with tonight's nightly run; undo takes the call back any time before then.</p>`,
    '<div class="review-actions">',
    '<button type="button" data-queue-undo>Undo the call</button>',
    '<button type="button" data-next>Next</button>',
    '</div>',
    '<p class="review-status" role="status"></p>',
    '</article>',
    '<div class="receipt-rule"></div>',
    `<p class="receipt-row"><span>Held words stay off the public site</span><span>Proposed thru ${shortDate(filedThru)}</span></p>`,
  ].join('\n');
}

export function renderDone(screen: ReviewScreen): string {
  return (
    '<p class="receipt-row"><span>Review queue</span><span>0 waiting</span></p>' +
    '<div class="receipt-rule"></div>' +
    '<p class="review-empty"><span class="stamp grey">All caught up</span></p>' +
    '<p class="receipt-about">Nothing is waiting for a call. New proposals arrive with the nightly run.</p>' +
    `<p class="receipt-row"><span></span><span>Proposed thru ${shortDate(screen.filed_thru)}</span></p>`
  );
}
