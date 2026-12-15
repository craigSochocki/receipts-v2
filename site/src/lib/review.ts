// HTML for the hidden blind review queue, and the decision row each call copies.
// Pure string builders so the tests can read the markup without a browser.

import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { ReviewItem, ReviewScreen } from './screens.generated';

const DASH = '—';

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

// One row for rules/seeds/review_decisions.csv, in its column order. Quotes every field, so a
// comma or quote in the reason stays inside it.
export function decisionRow(item: ReviewItem, decision: Decision, reason: string, decidedOn: string): string {
  const fields = [
    item.item_id,
    item.item_kind,
    item.bill_key ?? '',
    item.proposed_side ?? '',
    item.match_type,
    decision,
    reason.trim(),
    decidedOn,
  ];
  return fields.map((field) => `"${field.replace(/"/g, '""')}"`).join(',');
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
  return `<p>${title}${key}${summary}</p>`;
}

function proposal(item: ReviewItem): string {
  const side = item.proposed_side ? escapeHtml(item.proposed_side.toUpperCase()) : DASH;
  const matchType = MATCH_TYPES[item.match_type] ?? escapeHtml(item.match_type);
  return `<p class="receipt-about">Proposed: ${side} · ${matchType}</p>`;
}

function reviewItem(item: ReviewItem): string {
  const kind = KINDS[item.item_kind] ?? escapeHtml(item.item_kind);
  const id = escapeHtml(item.item_id);
  return `<li data-item="${id}">` +
    `<p class="receipt-about">${kind} · proposed ${shortDate(item.proposed_on)}</p>` +
    `<blockquote>${escapeHtml(item.exact_text)}</blockquote>` +
    `<p class="receipt-about">${source(item)}</p>` +
    bill(item) +
    proposal(item) +
    `<p class="receipt-about">Why the AI matched it: ${escapeHtml(item.reasoning)}</p>` +
    `<label>Your reason <input type="text" name="reason" /></label>` +
    `<p><button type="button" data-decision="approved">Copy approve row</button> ` +
    `<button type="button" data-decision="rejected">Copy reject row</button></p>` +
    `</li>`;
}

export function renderReview(screen: ReviewScreen): string {
  return [
    '<h1>Review queue</h1>',
    '<p class="receipt-about">A hidden page. Each item is an AI\'s proposed match of a letter, poll or statement ' +
      'to a bill. Names, party tags and party words of anyone speaking are hidden until you decide. ' +
      'Nothing here publishes until you approve it.</p>',
    '<p class="receipt-about">To decide: write a reason, tap a copy button, and add the row to ' +
      'rules/seeds/review_decisions.csv in a pull request. Approved rows publish with your reason.</p>',
    `<h2>Waiting (${number(screen.items.length)})</h2>`,
    screen.items.length
      ? `<ol class="review-list">${screen.items.map(reviewItem).join('')}</ol>`
      : '<p>Nothing is waiting for a call.</p>',
    `<p class="receipt-about">PROPOSED THRU ${shortDate(screen.filed_thru)}</p>`,
  ].join('\n');
}
