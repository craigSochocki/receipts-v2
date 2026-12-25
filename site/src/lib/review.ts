// HTML for the locked blind review queue: one waiting item at a time, one question, two buttons. A call
// moves straight to the next item, with an undo line above it. Pure string builders so the tests can read
// the markup without a browser.

import { billKeyLabel, plainTitle, undoKind } from './bill-title';
import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { ExplainersScreen, ReviewItem, ReviewScreen } from './screens.generated';

const KINDS: Record<string, string> = {
  funder_letter: 'Funder letter',
  poll: 'Poll question',
  ces_item: 'CES roll-call question',
  statement: 'Candidate statement',
  whats_in_it: "What's in it line",
  anti_democracy: 'Anti-democracy vote',
};

const MATCH_TYPES: Record<string, string> = {
  named_the_bill: 'It names the bill.',
  on_what_it_does: 'It takes a side on what the bill does.',
  no_bill_named: 'The AI says this is a promise that names no bill yet.',
  no_bill_one_read: 'The AI says this is a promise that names no bill. Only one AI read it.',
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

function billNamed(key: string, title: string | null): string {
  return `${escapeHtml(billKeyLabel(key))}${title ? ` · ${escapeHtml(plainTitle(title))}` : ''}`;
}

function proposal(item: ReviewItem): string {
  const matchType = MATCH_TYPES[item.match_type] ?? escapeHtml(item.match_type);
  // No bill named: there is no side to propose, only the kind of promise it is.
  if (!item.bill_key) return `<p>${matchType}</p>`;
  const side = item.proposed_side ? `<b>${escapeHtml(item.proposed_side)}</b> ` : 'about ';
  return `<p>The AI says this is ${side}<b>${billNamed(item.bill_key, item.bill_title)}</b>. ${matchType}</p>`;
}

// The long read, folded away behind one tap: nothing leaves the card, it just
// stops standing between Craig and the call.
function details(summary: string, parts: string[]): string {
  const body = parts.filter(Boolean).join('\n');
  return body ? `<details class="review-details"><summary>${summary}</summary>\n${body}\n</details>` : '';
}

function top(left: number): string {
  return `<p class="review-count">${number(left)} left</p>`;
}

const STATUS = '<p class="review-status" role="status"></p>';

export function renderCard(item: ReviewItem, left: number): string {
  const kind = KINDS[item.item_kind] ?? escapeHtml(item.item_kind);
  return [
    top(left),
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    '<h1>Did the AI get this right?</h1>',
    `<p class="review-why">${kind}</p>`,
    `<blockquote>${escapeHtml(item.exact_text)}</blockquote>`,
    proposal(item),
    '<div class="review-actions">',
    '<button type="button" class="review-approve" data-decision="approved">Yes</button>',
    '<button type="button" class="review-reject" data-decision="rejected">No</button>',
    '</div>',
    STATUS,
    details('More about this', [
      `<p>${source(item)}</p>`,
      item.bill_summary ? `<p>${escapeHtml(item.bill_summary)}</p>` : '',
      `<p>Why the AI matched it: ${escapeHtml(item.reasoning)}</p>`,
      '<label class="review-reason">Add a note (optional)<textarea name="reason" rows="2"></textarea></label>',
    ]),
    '</article>',
  ].join('\n');
}

// The line above the next card: what was just saved, and the way back.
export function renderSaved(outcome: string): string {
  return (
    `<div class="review-saved"><p role="status">Saved. ${escapeHtml(outcome)}</p>` +
    '<button type="button" data-undo>Undo</button></div>'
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
    // A massive rendering's pieces are part of the words readers flagged.
    ...('main_pieces' in entry ? { main_pieces: entry.main_pieces } : {}),
    // So is a consequence headline, where the rendering carries one.
    ...('headline' in entry ? { headline: entry.headline } : {}),
    // And the question and note, the card's face.
    ...(entry.question && entry.note ? { question: entry.question, note: entry.note } : {}),
  });
}

// The merged list's groups, in the order the work is done: reader flags first (the
// rendering is live and readers are complaining), then corrections (a regeneration
// Craig already sent back once), then held items, then the dbt proposals.
export interface QueueGroup {
  key: string;
  label: string;
  tier: number;
}

const QUEUE_GROUPS: Record<QueueItemView['kind'], QueueGroup> = {
  flag: { key: 'queue:flag', label: 'Flagged by readers', tier: 1 },
  correction: { key: 'queue:correction', label: 'Rewrites', tier: 2 },
  held: { key: 'queue:held', label: 'Stopped by a check', tier: 3 },
};

export function entryGroup(entry: MergedEntry): QueueGroup {
  if (entry.source === 'queue') return QUEUE_GROUPS[entry.item.kind];
  return {
    key: `dbt:${entry.item.item_kind}`,
    label: KINDS[entry.item.item_kind] ?? entry.item.item_kind,
    tier: 4,
  };
}

// The groups present in the list, in tier order (the dbt kinds in the order they
// first appear), each with its count still waiting for a call.
export function groupCounts(entries: MergedEntry[]): { group: QueueGroup; waiting: number }[] {
  const groups = new Map<string, { group: QueueGroup; waiting: number; first: number }>();
  entries.forEach((entry, index) => {
    const group = entryGroup(entry);
    const found = groups.get(group.key) ?? { group, waiting: 0, first: index };
    if (isWaiting(entry)) found.waiting += 1;
    groups.set(group.key, found);
  });
  return [...groups.values()]
    .sort((a, b) => a.group.tier - b.group.tier || a.first - b.first)
    .map(({ group, waiting }) => ({ group, waiting }));
}

// One list over both sources, waiting work first in priority tiers: flags by flag
// count (then filed date), corrections and held by filed date, dbt proposals by
// filed date. Decided queue items stay on the list after the waiting work, in
// filed order, so their undo is still there on the closing screen.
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
  const waitingList = merged.filter(({ entry }) => isWaiting(entry));
  const decidedList = merged.filter(({ entry }) => !isWaiting(entry));
  waitingList.sort((a, b) => {
    const ga = entryGroup(a.entry);
    const gb = entryGroup(b.entry);
    if (ga.tier !== gb.tier) return ga.tier - gb.tier;
    if (ga.key === QUEUE_GROUPS.flag.key && a.entry.source === 'queue' && b.entry.source === 'queue') {
      const byFlags = b.entry.item.flag_count - a.entry.item.flag_count;
      if (byFlags !== 0) return byFlags;
    }
    return a.filed - b.filed;
  });
  decidedList.sort((a, b) => a.filed - b.filed);
  return [...waitingList, ...decidedList].map(({ entry }) => entry);
}

// Only the dbt proposals can be approved in a batch: the call there is on a match
// the AI proposed. A queue item's rendering is itself the thing being judged, so
// queue items can only be batch-retired (a bare reject), never batch-approved.
export function canBatchApprove(group: QueueGroup): boolean {
  return group.key.startsWith('dbt:');
}

// The waiting items of one group, in list order: what a batch call would decide.
export function batchTargets(entries: MergedEntry[], groupKey: string): MergedEntry[] {
  return entries.filter((entry) => isWaiting(entry) && entryGroup(entry).key === groupKey);
}

// Below this many waiting in one group, answering one at a time is the shorter way.
export const BULK_MINIMUM = 5;

// What a bare "no" means for a whole group, in the words of what happens next.
const BULK_REJECT: Record<string, string> = {
  'queue:flag': 'Keep all as they are',
  'queue:correction': 'Use none of these',
  'queue:held': 'Use none of these',
};

function bulkWords(group: QueueGroup, decision: Decision): string {
  if (decision === 'approved') return 'Yes to all';
  return BULK_REJECT[group.key] ?? 'No to all';
}

// Folded under the card: answer a whole group at once, offered only for the groups
// big enough to need it. Empty when none is.
export function renderBulk(entries: MergedEntry[]): string {
  const rows = groupCounts(entries)
    .filter(({ waiting: count }) => count >= BULK_MINIMUM)
    .map(({ group, waiting: count }) => {
      const button = (decision: Decision) =>
        `<button type="button" data-batch="${decision}" data-group="${escapeHtml(group.key)}">${bulkWords(group, decision)}</button>`;
      return (
        `<p class="review-bulk-row"><span>${escapeHtml(group.label)} (${number(count)})</span>` +
        `<span>${canBatchApprove(group) ? button('approved') : ''}${button('rejected')}</span></p>`
      );
    });
  return rows.length ? details('Answer many at once', rows) : '';
}

// The confirm step before a batch runs: it names the count and the group.
export function renderBulkConfirm(group: QueueGroup, count: number, decision: Decision): string {
  return (
    `<div class="review-card"><h1>${bulkWords(group, decision)}?</h1>` +
    `<p>This answers ${number(count)} waiting: ${escapeHtml(group.label)}.</p>` +
    '<div class="review-actions">' +
    '<button type="button" data-batch-confirm>Confirm</button>' +
    '<button type="button" data-batch-cancel>Cancel</button>' +
    `</div>${STATUS}</div>`
  );
}

interface Rendering {
  plain_english: string;
  if_it_passes: string;
  short_line: string;
  // A massive rendering's main pieces, present only on that treatment's words.
  main_pieces?: string[];
  // A consequence headline, present only on an undo-style resolution's words.
  headline?: string;
  // The card's question and the note under it, absent on words made before it asked one.
  question?: string;
  note?: string;
}

// The rendering as its fields when the stored text parses as one; null when
// it doesn't (a gate failure's answer, kept exactly as it came back).
function parseRendering(rendering: string | null): Rendering | null {
  if (rendering === null) return null;
  try {
    const parsed = JSON.parse(rendering) as Record<string, unknown>;
    if (
      typeof parsed.plain_english === 'string' &&
      typeof parsed.if_it_passes === 'string' &&
      typeof parsed.short_line === 'string'
    ) {
      const rendering: Rendering = {
        plain_english: parsed.plain_english,
        if_it_passes: parsed.if_it_passes,
        short_line: parsed.short_line,
      };
      if (
        Array.isArray(parsed.main_pieces) &&
        parsed.main_pieces.every((piece) => typeof piece === 'string')
      ) {
        rendering.main_pieces = parsed.main_pieces as string[];
      }
      if (typeof parsed.headline === 'string' && parsed.headline.trim()) {
        rendering.headline = parsed.headline;
      }
      if (typeof parsed.question === 'string' && typeof parsed.note === 'string') {
        rendering.question = parsed.question;
        rendering.note = parsed.note;
      }
      return rendering;
    }
  } catch {
    // not JSON: the raw words are the whole rendering
  }
  return null;
}

// The words as a reader meets them: the question and its note, then the longer text.
// Words made before the card asked a question lead with their headline or one-line
// version. An answer that does not parse shows raw, in a blockquote, escaped.
function renderingWords(rendering: string | null): string {
  if (rendering === null) return '';
  const parsed = parseRendering(rendering);
  if (!parsed) return `<blockquote>${escapeHtml(rendering)}</blockquote>`;
  const lead = parsed.question
    ? `<p class="review-lead">${escapeHtml(parsed.question)}</p><p>${escapeHtml(parsed.note ?? '')}</p>`
    : `<p class="review-lead">${escapeHtml(parsed.headline ?? parsed.short_line)}</p>`;
  const pieces = parsed.main_pieces?.length
    ? `<ul>${parsed.main_pieces.map((piece) => `<li>${escapeHtml(piece)}</li>`).join('')}</ul>`
    : '';
  return (
    `<div class="review-words">${lead}<p>${escapeHtml(parsed.plain_english)}</p>${pieces}` +
    `<p>${escapeHtml(parsed.if_it_passes)}</p></div>`
  );
}

// The words the card's face leaves out: readers see these lines elsewhere.
function renderingRest(rendering: string | null): string {
  const parsed = parseRendering(rendering);
  if (!parsed) return '';
  const rest = [parsed.question ? parsed.headline : undefined, parsed.question || parsed.headline ? parsed.short_line : undefined];
  return rest.filter((line) => line !== undefined).map((line) => `<p>Also shown to readers: ${escapeHtml(line)}</p>`).join('');
}

const SOURCE_CHANGED = /summary changed after/i;

// Why the item is here, in one plain sentence.
export function queueWhy(item: QueueItemView): string {
  if (item.kind === 'flag') {
    return item.flag_count === 1 ? 'A reader said this looks wrong.' : `${number(item.flag_count)} readers said this looks wrong.`;
  }
  if (item.kind === 'correction') return 'This is the rewrite you asked for.';
  if (SOURCE_CHANGED.test(item.reasoning ?? '')) return 'The official summary changed after this was written, so it may be out of date.';
  return 'An automatic check stopped this before it went live.';
}

// What a rewrite is told when Craig sends one back without saying why. It must never be
// empty: the nightly reads a reject with no reason as "don't use this at all".
export function rewriteReason(item: QueueItemView, typed: string): string {
  if (typed.trim()) return typed.trim();
  if (item.kind === 'held' && SOURCE_CHANGED.test(item.reasoning ?? '')) {
    return 'The official summary changed. Write it again from the current summary.';
  }
  return 'This is wrong or hard to follow. Check it against the source and write it again more plainly.';
}

// What a call on a queue item does next, in one sentence.
export function queueOutcome(item: QueueItemView): string {
  if (item.kind === 'flag' && item.decision === 'rejected' && !item.decision_reason) return 'It stays as it is.';
  if (item.kind !== 'flag' && item.decision === 'approved') return 'It goes live with the next daily update.';
  if (item.kind === 'flag' || item.decision_reason) return 'It will be rewritten, then come back here.';
  return "This version won't be used.";
}

type QueueEntry = Extract<MergedEntry, { source: 'queue' }>;

// Two answers on the card: it is fine, or fix it. A flagged rendering is already live, so
// "Looks good" is the nightly's bare reject there (dismiss the flag); on a held or corrected
// one it is the approve that publishes it. "Fix it" opens the box and always sends a reason.
export function renderQueueCard(entry: QueueEntry, left: number): string {
  const { item } = entry;
  return [
    top(left),
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<h1>${item.kind === 'flag' ? 'Is this OK to keep showing?' : 'Is this OK to show people?'}</h1>`,
    `<p class="review-why">${queueWhy(item)}</p>`,
    // An undo-style resolution's title is a long formula, and the words below say what it does.
    `<p class="review-bill">${billNamed(item.bill_key, undoKind(item.bill_title ?? '') ? null : item.bill_title)}</p>`,
    renderingWords(entry.rendering),
    '<div class="review-actions" data-answers>',
    `<button type="button" class="review-approve" data-decision="${item.kind === 'flag' ? 'rejected' : 'approved'}">Looks good</button>`,
    '<button type="button" class="review-reject" data-fix>Fix it</button>',
    '</div>',
    '<div class="review-fix" hidden>',
    '<label class="review-reason">What should change? (optional)<textarea name="reason" rows="3" maxlength="1000"></textarea></label>',
    '<div class="review-actions">',
    '<button type="button" class="review-approve" data-rewrite>Rewrite it</button>',
    '<button type="button" data-fix-cancel>Cancel</button>',
    '</div>',
    item.kind === 'flag'
      ? ''
      : '<button type="button" class="review-link" data-decision="rejected">Don’t rewrite it, just don’t use this version</button>',
    '</div>',
    STATUS,
    details('Compare with the official summary', [
      item.bill_summary ? `<p>${escapeHtml(item.bill_summary)}</p>` : '',
      renderingRest(entry.rendering),
      item.kind !== 'flag' && item.reasoning ? `<p>Why it is here: ${escapeHtml(item.reasoning)}</p>` : '',
    ]),
    '</article>',
  ]
    .filter(Boolean)
    .join('\n');
}

// The calls the nightly hasn't taken yet: each can be undone until it does (design rule R6).
export function renderDecided(entries: MergedEntry[]): string {
  const rows = entries
    .filter((entry): entry is QueueEntry => entry.source === 'queue' && !isWaiting(entry))
    .map(
      ({ item }) =>
        `<li><span><b>${escapeHtml(billKeyLabel(item.bill_key))}</b> ${escapeHtml(queueOutcome(item))}</span>` +
        `<button type="button" data-queue-undo="${escapeHtml(item.item_id)}">Undo</button></li>`,
    );
  return rows.length ? `<h2>You answered</h2><ul class="review-decided">${rows.join('')}</ul>` : '';
}

export function renderDone(entries: MergedEntry[]): string {
  return (
    '<div class="review-card"><h1>All caught up</h1>' +
    '<p>Nothing needs you right now. New items arrive with the daily update.</p>' +
    `${renderDecided(entries)}${STATUS}</div>`
  );
}
