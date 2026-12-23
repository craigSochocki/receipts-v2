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

function proposal(item: ReviewItem): string {
  const matchType = MATCH_TYPES[item.match_type] ?? escapeHtml(item.match_type);
  // No bill named: there is no side to propose, only the kind of promise it is.
  if (!item.bill_key) return `<p class="review-proposal">Proposed: ${matchType}</p>`;
  const side = item.proposed_side ? escapeHtml(item.proposed_side.toUpperCase()) : DASH;
  return `<p class="review-proposal">Proposed: <b>${side}</b> · ${matchType}</p>`;
}

// The long read, folded away behind one tap: nothing leaves the card, it just
// stops standing between Craig and the call.
function details(parts: string[]): string {
  const body = parts.filter(Boolean).join('\n');
  return body ? `<details class="review-details"><summary>Details</summary>\n${body}\n</details>` : '';
}

export function renderCard(item: ReviewItem, left: number, filedThru: string | null): string {
  const kind = KINDS[item.item_kind] ?? escapeHtml(item.item_kind);
  // A promise that names no bill has nothing on the card but the words themselves:
  // they go on the face, and the identity line drops the empty bill slots.
  const noBill = !item.bill_key;
  const title = item.bill_title ? `<b>${escapeHtml(item.bill_title)}</b>` : `<b>${DASH}</b>`;
  const key = item.bill_key ? ` (${escapeHtml(item.bill_key)})` : '';
  const identity = noBill
    ? `${kind} · proposed ${shortDate(item.proposed_on)}`
    : `${kind} · ${title}${key} · proposed ${shortDate(item.proposed_on)}`;
  const text = `<blockquote>${escapeHtml(item.exact_text)}</blockquote>`;
  return [
    `<p class="receipt-row"><span>Review queue</span><span>${number(left)} waiting</span></p>`,
    '<div class="receipt-rule"></div>',
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<p class="receipt-about">${identity}</p>`,
    proposal(item),
    ...(noBill ? [text] : []),
    details([
      ...(noBill ? [] : [text]),
      `<p class="receipt-about">${source(item)}</p>`,
      item.bill_summary ? `<p class="review-bill">${escapeHtml(item.bill_summary)}</p>` : '',
      `<p class="receipt-about">Why the AI matched it: ${escapeHtml(item.reasoning)}</p>`,
    ]),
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
  flag: { key: 'queue:flag', label: 'Flags', tier: 1 },
  correction: { key: 'queue:correction', label: 'Corrections', tier: 2 },
  held: { key: 'queue:held', label: 'Held items', tier: 3 },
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
// filed order, so their undo is still there when Craig reaches the end of it.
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

export function renderChips(entries: MergedEntry[], active: string): string {
  const chip = (key: string, label: string, count: number) =>
    `<button type="button" class="review-chip" data-filter="${escapeHtml(key)}" aria-pressed="${active === key}">${escapeHtml(label)} · ${number(count)}</button>`;
  const chips = [chip('all', 'All', entries.filter(isWaiting).length)];
  for (const { group, waiting: count } of groupCounts(entries)) chips.push(chip(group.key, group.label, count));
  return `<div class="review-chips">${chips.join('')}</div>`;
}

function batchButtons(group: QueueGroup): string {
  return [
    canBatchApprove(group)
      ? `<button type="button" data-batch="approved" data-group="${escapeHtml(group.key)}">Approve all</button>`
      : '',
    `<button type="button" data-batch="rejected" data-group="${escapeHtml(group.key)}">Retire all</button>`,
  ]
    .filter(Boolean)
    .join('');
}

// The batch bar: one row per group with work waiting (just the filtered group when
// a chip is picked), plus the status line the batch run reports into. The row says
// the count only — the card header already says "N waiting", and the page speaks
// with one voice per number.
export function renderBatchBar(entries: MergedEntry[], active: string): string {
  const rows = groupCounts(entries)
    .filter(({ group, waiting: count }) => count > 0 && (active === 'all' || active === group.key))
    .map(
      ({ group, waiting: count }) =>
        `<p class="review-batch-row"><span>${escapeHtml(group.label)} · ${number(count)}</span>` +
        `<span class="review-batch-actions">${batchButtons(group)}</span></p>`,
    );
  return `<div class="review-batch">${rows.join('')}<p class="review-batch-status" role="status"></p></div>`;
}

// The confirm step before a batch runs: it names the count and the group.
export function renderBatchConfirm(group: QueueGroup, count: number, decision: Decision): string {
  const verb = decision === 'approved' ? 'Approve' : 'Retire';
  const noun = group.key.startsWith('dbt:') ? `${group.label} items` : group.label;
  return (
    `<div class="review-batch"><p class="review-batch-row"><span>${verb} all ${number(count)} ${escapeHtml(noun)}?</span>` +
    '<span class="review-batch-actions">' +
    '<button type="button" data-batch-confirm>Confirm</button>' +
    '<button type="button" data-batch-cancel>Cancel</button>' +
    '</span></p><p class="review-batch-status" role="status"></p></div>'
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

// The short form the call is made on: the one-line verdict, then the plain words.
// A massive rendering's pieces are its substance, so they ride in the short form
// too; the if-it-passes line is what folds away (renderingRest). An answer that
// does not parse shows raw, in a blockquote, escaped.
function renderingShort(rendering: string | null): string {
  if (rendering === null) return '';
  const parsed = parseRendering(rendering);
  if (!parsed) return `<blockquote>${escapeHtml(rendering)}</blockquote>`;
  const pieces = parsed.main_pieces?.length
    ? `<ul>${parsed.main_pieces.map((piece) => `<li>${escapeHtml(piece)}</li>`).join('')}</ul>`
    : '';
  const asked = parsed.question
    ? `<p><b>${escapeHtml(parsed.question)}</b></p><p>${escapeHtml(parsed.note ?? '')}</p>`
    : '';
  const headline = parsed.headline ? `<p><b>${escapeHtml(parsed.headline)}</b></p>` : '';
  return (
    `<div class="review-rendering">${asked}<p class="receipt-about">${escapeHtml(parsed.short_line)}</p>` +
    `${headline}<p>${escapeHtml(parsed.plain_english)}</p>${pieces}</div>`
  );
}

// What the short form leaves out — the if-it-passes line — folded into Details.
function renderingRest(rendering: string | null): string {
  const parsed = parseRendering(rendering);
  return parsed ? `<p>${escapeHtml(parsed.if_it_passes)}</p>` : '';
}

// The card's one identity line: the bill, named by title and key.
function queueIdentity(item: QueueItemView): string {
  const title = item.bill_title ? `<b>${escapeHtml(item.bill_title)}</b>` : `<b>${DASH}</b>`;
  return `${title} (${escapeHtml(item.bill_key)})`;
}

function queueSummary(item: QueueItemView): string {
  return item.bill_summary ? `<p class="review-bill">${escapeHtml(item.bill_summary)}</p>` : '';
}

// A flag's count is the reason it sits at the top of the list, so it stays on the
// card's face; the held and correction reasoning prose folds into Details instead.
function queueFlagLine(item: QueueItemView): string {
  return (
    `<p class="receipt-about">Flagged by readers · ${number(item.flag_count)} ` +
    `${item.flag_count === 1 ? 'flag' : 'flags'} — the rendering above is the published one they saw.</p>`
  );
}

function queueReasoning(item: QueueItemView): string {
  if (item.kind === 'flag') return '';
  return item.reasoning ? `<p class="receipt-about">${escapeHtml(item.reasoning)}</p>` : '';
}

// What the two buttons do to a queue item, said on the card in as few words as
// they allow (design rule R2).
const QUEUE_HINTS: Record<QueueItemView['kind'], string> = {
  held: 'Reject + reason = regenerate · Reject alone = retire',
  correction: 'Reject + reason = regenerate again · Reject alone = retire',
  flag: 'Approve or reject + reason = regenerate · Reject alone = dismiss',
};

const QUEUE_KIND_WORDS: Record<QueueItemView['kind'], string> = {
  held: 'Held',
  correction: 'Correction',
  flag: 'Flag',
};

export function renderQueueCard(entry: Extract<MergedEntry, { source: 'queue' }>, left: number, filedThru: string | null): string {
  const { item } = entry;
  return [
    `<p class="receipt-row"><span>Review queue</span><span>${number(left)} waiting</span></p>`,
    '<div class="receipt-rule"></div>',
    `<article class="review-card" data-item="${escapeHtml(item.item_id)}">`,
    `<p class="receipt-about">Plain-English rendering · ${QUEUE_KIND_WORDS[item.kind]} · ${queueIdentity(item)} · filed ${shortDate(item.first_filed_at.slice(0, 10))}</p>`,
    renderingShort(entry.rendering),
    item.kind === 'flag' ? queueFlagLine(item) : '',
    details([renderingRest(entry.rendering), queueSummary(item), queueReasoning(item)]),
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
    `<p class="receipt-about">Plain-English rendering · ${QUEUE_KIND_WORDS[item.kind]} · ${queueIdentity(item)} · filed ${shortDate(item.first_filed_at.slice(0, 10))}</p>`,
    renderingShort(entry.rendering),
    item.kind === 'flag' ? queueFlagLine(item) : '',
    details([renderingRest(entry.rendering), queueSummary(item), queueReasoning(item)]),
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
