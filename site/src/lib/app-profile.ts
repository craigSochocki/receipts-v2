// The member profile, slice 1 (docs/superpowers/specs/2026-12-15-member-profile-design.md): who funds a member,
// biggest first, and under each funder the member's votes on the bills it lobbied on, beside the challenger's money
// from the same funder. Behavior with evidence only: no line says why a member voted. Pure builders, so tests read
// the markup.

import { filingLink } from './filing-link';
import { money } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import { partyDot } from './party-dot';
import type { ProfileBill, ProfileFunder, ProfileGift, ProfileScreen, ProfileVote } from './screens.generated';

export const FUNDERS_SHOWN = 10;

const DASH = '—';
const PARTIES: Record<string, string> = { DEM: 'Democrat', REP: 'Republican', IND: 'Independent' };
const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

function seat(screen: ProfileScreen): string {
  if (screen.candidate_id.startsWith('S')) return `${screen.state} Senate`;
  return screen.district === '00' ? `${screen.state} at large` : `${screen.state}-${screen.district ?? '??'}`;
}

function party(code: string | null): string {
  return code === null ? 'Party not filed' : PARTIES[code] ?? code;
}

function memberHead(screen: ProfileScreen): string {
  return `<div><p class="pf-name">${partyDot(screen.party)}${escapeHtml(screen.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(screen.party))} · ${escapeHtml(seat(screen))}${screen.is_incumbent ? ' · incumbent' : ''}</p></div>`;
}

function challengerHead(screen: ProfileScreen): string {
  const challenger = screen.challenger;
  if (challenger === null) return '';
  const others = screen.other_challengers > 0 ? ` · ${plural(screen.other_challengers, 'other has', 'others have')} filed` : '';
  return `<div><p class="pf-name">${partyDot(challenger.party)}${escapeHtml(challenger.display_name ?? 'Name not filed')}</p>` +
    `<p class="xs mut">${escapeHtml(party(challenger.party))} · challenger · raised ${escapeHtml(challenger.raised_cents === null ? DASH : money(challenger.raised_cents))}${escapeHtml(others)}</p></div>`;
}

function header(screen: ProfileScreen): string {
  if (screen.challenger === null) {
    return memberHead(screen) + '<p class="sm mut">No challenger has filed for this seat\'s next election yet.</p>';
  }
  return `<div class="pf-row pf-head">${memberHead(screen)}${challengerHead(screen)}</div>`;
}

function giftLine(gift: ProfileGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ` +
    `FEC row ${escapeHtml(gift.source_id)} · ${image}</div>`;
}

function voteLine(vote: ProfileVote): string {
  const [, , chamber, number] = vote.roll.split('-');
  const roll = `${chamber === 'H' ? 'House' : 'Senate'} roll call ${number}`;
  return `<div class="xs pf-vote ${escapeHtml(vote.position)}"><strong>${escapeHtml(POSITIONS[vote.position] ?? vote.position)}</strong>` +
    ` · ${escapeHtml(shortDate(vote.vote_date))} · ${link(vote.source_url, roll)}</div>`;
}

function billBlock(bill: ProfileBill): string {
  const filings = bill.filings.map((url, i) => link(url, `filing ${i + 1}`)).join(', ');
  return `<div class="pf-bill"><div class="sm">${link(bill.congressgov_url, bill.title)}</div>` +
    bill.votes.map(voteLine).join('') +
    `<div class="fid">Lobbied on in ${plural(bill.filings.length, 'filing')}: ${filings}</div></div>`;
}

function votes(funder: ProfileFunder): string {
  if (funder.bills.length === 0) {
    const lobbied = funder.lobbied_bill_count > 0 ? ` Lobbied on ${plural(funder.lobbied_bill_count, 'bill')}.` : '';
    return `<p class="xs mut pf-votes">No matching votes yet.${escapeHtml(lobbied)}</p>`;
  }
  const count = `Voted on ${funder.bills.length} of the ${plural(funder.lobbied_bill_count, 'bill')} it lobbied on`;
  return `<div class="pf-votes"><p class="xs">${escapeHtml(count)}</p>${funder.bills.map(billBlock).join('')}</div>`;
}

function memberCell(funder: ProfileFunder): string {
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(money(funder.amount_cents))}</div>` +
    `<details class="pf-gifts"><summary class="xs mut">${plural(funder.gift_count, 'filed gift')}</summary>${funder.gifts.map(giftLine).join('')}</details>` +
    `${votes(funder)}</div>`;
}

function challengerCell(funder: ProfileFunder): string {
  const amount = funder.challenger_amount_cents === null ? DASH : money(funder.challenger_amount_cents);
  return `<div class="pf-cell"><div class="pf-money">${escapeHtml(amount)}</div><p class="xs mut">No votes yet.</p></div>`;
}

function funderRow(funder: ProfileFunder, place: number, withChallenger: boolean): string {
  const cells = withChallenger
    ? `<div class="pf-row">${memberCell(funder)}${challengerCell(funder)}</div>`
    : memberCell(funder);
  return `<section class="pf-fund"><p class="kick">Funder ${place}: ${escapeHtml(funder.name)}</p>${cells}</section>`;
}

function funderRows(screen: ProfileScreen, shown: number): string {
  if (screen.funders.length === 0) {
    return '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member yet.</p>';
  }
  const rows = screen.funders.slice(0, shown).map((funder, i) => funderRow(funder, i + 1, screen.challenger !== null));
  const more = screen.funders.length > shown
    ? `<button type="button" class="rate" id="funders-all">Show all ${screen.funders.length} funders</button>`
    : '';
  return rows.join('') + more;
}

export function renderProfile(screen: ProfileScreen, shown: number = FUNDERS_SHOWN): string {
  const retrieved = screen.lobbying_retrieved_on === null ? '' : `, retrieved ${shortDate(screen.lobbying_retrieved_on)}`;
  return [
    '<p class="kick">Profile</p>',
    header(screen),
    '<p class="kick">Who funds them, biggest first</p>',
    '<p class="xs mut">Committees that gave, refunds netted. Under each: the member\'s votes on the bills it lobbied on. ' +
      'A lobbying filing says a funder lobbied on a bill, not which side it took.</p>',
    funderRows(screen, shown),
    `<p class="sm"><a class="lnk" href="/receipts/app/member?id=${escapeHtml(screen.candidate_id)}">Every gift, people included ›</a></p>`,
    `<p class="xs mut">Filed thru ${escapeHtml(shortDate(screen.filed_thru))} · Lobbying filings from lda.gov${escapeHtml(retrieved)}</p>`,
  ].join('');
}
