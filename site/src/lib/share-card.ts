// The share card (SPEC.md, Door 2; the prototype's "Share your receipt"): the verdict slip with the member, the stamp and
// the score, and none of the visitor's answers or dials. What is shared is a line of text and a link to the home page, so
// the recipient rates the bills for themselves. No image is made: a text share works in every browser. The why-the-stamp
// sentence comes along with every chip closed (Craig's redesign, Dec 14, 2026). Pure.

import { whyOf, type Scorecard } from './app-verdict';
import { escapeHtml } from './member-receipt';
import { partyDot } from './party-dot';
import { renderStamp } from './verdict-stamp';

export const SHARE_URL = 'https://receipts-v2.pages.dev/';

interface Who {
  name: string;
  party: string | null;
  seat: string;
  chamber: 'H' | 'S';
}

export function shareText(who: Who, card: Scorecard): string {
  return `${who.name}: ${card.result.stamp}, ${card.result.score} of 100 on real votes and real money. Check yours:`;
}

export function shareCard(who: Who, card: Scorecard): string {
  const where = `${who.chamber === 'H' ? 'House' : 'Senate'} ${who.seat}`;
  return '<div class="slip"><div class="rcpt"><div class="rh">THE RECEIPTS</div>' +
    `<div class="ln xs mut"><span>VERDICT</span><span>${escapeHtml(where)}</span></div>` +
    `<div class="who">${partyDot(who.party)}${escapeHtml(who.name)}</div>` +
    `${renderStamp(card.result.score, card.result.stamp)}${whyOf(card, 'share-why')}` +
    '<div class="barcode" aria-hidden="true"></div></div></div>';
}

export function shareSheet(who: Who, card: Scorecard): { title: string; html: string } {
  return {
    title: 'Share your receipt',
    html: '<p class="sm mut">The card is the verdict only. Your answers are not shared.</p>' +
      `${shareCard(who, card)}<button type="button" class="btn full" id="share-go">Share</button>` +
      '<p class="xs mut" id="share-note" hidden></p>',
  };
}
