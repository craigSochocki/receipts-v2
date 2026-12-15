// HTML for the locked blind review queue: one waiting item at a time, Approve or Reject, and the
// SAVED stamp with its undo. Pure string builders so the tests can read the markup without a browser.

import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { ReviewItem, ReviewScreen } from './screens.generated';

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

export function renderDone(screen: ReviewScreen): string {
  return (
    '<p class="receipt-row"><span>Review queue</span><span>0 waiting</span></p>' +
    '<div class="receipt-rule"></div>' +
    '<p class="review-empty"><span class="stamp grey">All caught up</span></p>' +
    '<p class="receipt-about">Nothing is waiting for a call. New proposals arrive with the nightly run.</p>' +
    `<p class="receipt-row"><span></span><span>Proposed thru ${shortDate(screen.filed_thru)}</span></p>`
  );
}
