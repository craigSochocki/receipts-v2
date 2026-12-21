// The challenger comparison of the member profile (app-profile.ts): funder by funder,
// member beside challenger. Extracted from app-profile.ts (hygiene finding D1) with
// its rendering unchanged.

import { donorBlocs } from './app-profile-blocs';
import { allButton, NO_RECEIPTS, votes } from './app-profile-funders';
import { giftLine, giftLines } from './app-profile-gifts';
import { money } from './format';
import { partyDot } from './party-dot';
import { escapeHtml } from './member-receipt';
import type { ProfileFunder, ProfileScreen } from './screens.generated';

const DASH = '—';
const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

function isSenate(screen: ProfileScreen): boolean {
  return screen.candidate_id.startsWith('S');
}

function seat(screen: ProfileScreen): string {
  if (isSenate(screen)) return `${screen.state} Senate`;
  return screen.district === '00' ? `${screen.state} at large` : `${screen.state}-${screen.district ?? '??'}`;
}

function party(code: string | null): string {
  return code === null ? 'Party not filed' : PARTIES[code] ?? code;
}

// ---- The compare view (slice 1): funder by funder, member beside challenger ----

function memberHead(screen: ProfileScreen): string {
  return `<div><p class="pf-name">${partyDot(screen.party)}${escapeHtml(screen.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(screen.party))} · ${escapeHtml(seat(screen))}${screen.is_incumbent ? ' · incumbent' : ''}</p></div>`;
}

function challengerHead(screen: ProfileScreen): string {
  const challenger = screen.challenger;
  if (challenger == null) return '';
  const others = screen.other_challengers > 0 ? ` · ${plural(screen.other_challengers, 'other has', 'others have')} filed` : '';
  return `<div><p class="pf-name">${partyDot(challenger.party)}${escapeHtml(challenger.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(challenger.party))} · challenger · raised ${escapeHtml(challenger.raised_cents === null ? DASH : money(challenger.raised_cents))}${escapeHtml(others)}</p></div>`;
}

function memberCell(funder: ProfileFunder): string {
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(money(funder.amount_cents))}</div>${donorBlocs(funder)}` +
    `<details class="pf-gifts"><summary class="xs mut">${plural(funder.gift_count, 'filed gift')}</summary>${giftLines(funder.gifts.map(giftLine), funder.committee_id)}</details>` +
    `${votes(funder)}</div>`;
}

function challengerCell(funder: ProfileFunder): string {
  const amount = funder.challenger_amount_cents === null ? DASH : money(funder.challenger_amount_cents);
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(amount)}</div><p class="xs mut">No votes yet.</p></div>`;
}

function compareRow(funder: ProfileFunder, place: number): string {
  const conduit = funder.donor_count === null ? '' : ' <span class="pf-tag">Conduit</span>';
  return `<section class="pf-fund"><p class="kick">Funder ${place}: ${escapeHtml(funder.name)}${conduit}</p>` +
    `<div class="pf-row">${memberCell(funder)}${challengerCell(funder)}</div></section>`;
}

export function compareView(screen: ProfileScreen, shown: number): string {
  const rows = screen.funders.length === 0
    ? NO_RECEIPTS
    : screen.funders.slice(0, shown).map((funder, i) => compareRow(funder, i + 1)).join('') + allButton(screen.funders.length, shown);
  return '<p><button type="button" class="lnk" data-view="profile">‹ Back to profile</button></p>' +
    `<div class="pf-row pf-head">${memberHead(screen)}${challengerHead(screen)}</div>` +
    '<h2 class="pf-q" id="pf-funders" tabindex="-1">Who funds each of them?</h2>' +
    '<p class="pf-lg">Committees that gave, donors\' gifts they passed on included, refunds netted. A lobbying filing says a funder lobbied on a bill, not which side it took.</p>' +
    rows;
}
