// The gift lines of the member profile (app-profile.ts): one filed gift as a line, and the
// toggle that hides the gifts past the first screenful. Extracted from app-profile.ts
// (hygiene finding D1) with its rendering unchanged.

import { filingLink } from './filing-link';
import { money } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { ProfileGift } from './screens.generated';

export const GIFTS_SHOWN = 10;

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

// A donor's gift the committee passed on, as the member's committee filed it.
export function earmarkNote(gift: { earmarked: boolean }): string {
  return gift.earmarked ? 'passed on from a donor · ' : '';
}

// A gift line wraps only between its parts, never through the middle of an FEC row or image number:
// each part is a nowrap span (the .pf-fid-s rule in app.css), so the eye keeps every number whole.
export function giftLine(gift: ProfileGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid"><span class="pf-fid-s">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ${earmarkNote(gift)}</span> ` +
    `<span class="pf-fid-s">FEC row ${escapeHtml(gift.source_id)} ·</span> <span class="pf-fid-s">${image}</span></div>`;
}

// A funder's gifts past the first screenful wait behind a toggle that profile.astro flips in place,
// so opening it never redraws the page or closes the funder row the visitor is reading.
export function giftLines(lines: string[], id: string): string {
  if (lines.length <= GIFTS_SHOWN) return lines.join('');
  const panel = `pf-gifts-${id.replace(/[^A-Za-z0-9-]/g, '-')}`;
  return lines.slice(0, GIFTS_SHOWN).join('') +
    `<div id="${panel}" hidden>${lines.slice(GIFTS_SHOWN).join('')}</div>` +
    `<button type="button" class="pf-t" data-gifts aria-expanded="false" aria-controls="${panel}" ` +
    `data-show="Show all ${lines.length} gifts" data-hide="Show the first ${GIFTS_SHOWN} gifts">Show all ${lines.length} gifts</button>`;
}
