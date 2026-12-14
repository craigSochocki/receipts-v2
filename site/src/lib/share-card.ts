// The share card (SPEC.md, Door 2; the prototype's "Share your receipt"): the verdict slip with the member, the stamp and
// the percent, and none of the visitor's answers. What is shared is a line of text and a link to the home page, so the
// recipient rates the bills for themselves. No image is made: a text share works in every browser. The why-the-stamp
// sentence comes along with every chip closed (Craig's redesign, Dec 14, 2026). Pure.

import { escapeHtml } from './member-receipt';
import { partyDot } from './party-dot';
import { renderStamp, verdictOf } from './verdict-stamp';
import { renderWhy } from './verdict-why';

export const SHARE_URL = 'https://receipts-v2.pages.dev/';

const VERDICT_WORDS = { earned: 'EARNED IT', notice: 'ON NOTICE', not_for_you: 'NOT FOR YOU', none: '' };

interface Who {
  name: string;
  party: string | null;
  seat: string;
  chamber: 'H' | 'S';
  mark?: string | null;
  aipac_cents?: number | null;
}

export function shareText(who: Who, percent: number): string {
  return `${who.name}: ${VERDICT_WORDS[verdictOf(percent)]}, ${percent}% match with how I rated real bills. Check yours:`;
}

export function shareCard(who: Who, percent: number, counted: number): string {
  const where = `${who.chamber === 'H' ? 'House' : 'Senate'} ${who.seat}`;
  return '<div class="slip"><div class="rcpt"><div class="rh">THE RECEIPTS</div>' +
    `<div class="ln xs mut"><span>VERDICT</span><span>${escapeHtml(where)}</span></div>` +
    `<div class="who">${partyDot(who.party)}${escapeHtml(who.name)}</div>` +
    `${renderStamp(percent, counted)}` +
    `${renderWhy({ verdict: verdictOf(percent), mark: who.mark ?? null, aipac_cents: who.aipac_cents ?? null }, 'share-why')}` +
    `<div class="barcode" aria-hidden="true"></div></div></div>`;
}

export function shareSheet(who: Who, percent: number, counted: number): { title: string; html: string } {
  return {
    title: 'Share your receipt',
    html: '<p class="sm mut">The card is the verdict only. Your answers are not shared.</p>' +
      `${shareCard(who, percent, counted)}<button type="button" class="btn full" id="share-go">Share</button>` +
      '<p class="xs mut" id="share-note" hidden></p>',
  };
}
