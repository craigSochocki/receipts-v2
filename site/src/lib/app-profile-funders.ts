// The funder rows of the member profile (app-profile.ts): who gave, what they lobbied on,
// and how the member voted on it — this term and across all cycles. Extracted from
// app-profile.ts (hygiene finding D1) with its rendering unchanged. fundSection, the
// section shell, stays in app-profile.ts and calls funderList / careerFunderList here.

import { donorBlocs } from './app-profile-blocs';
import { earmarkNote, giftLine, giftLines } from './app-profile-gifts';
import { filingLink } from './filing-link';
import { money } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type {
  ProfileAllCycles, ProfileBill, ProfileCareerFunder, ProfileCareerGift, ProfileFunder,
  ProfileScreen, ProfileVote,
} from './screens.generated';

const POSITIONS: Record<string, string> = { yes: 'Voted yes', no: 'Voted no', present: 'Voted present', not_voting: 'Did not vote' };
const SQUARES_SHOWN = 18;

function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}

// Only https links leave the page; anything else shows as text.
function link(url: string | null, label: string): string {
  return url !== null && url.startsWith('https://')
    ? `<a href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

// FEC's two-year cycle, named by both years: 2024 reads 2023–24.
function cycleName(cycle: number): string {
  return `${cycle - 1}–${String(cycle).slice(2)}`;
}

// A few words behind a ⓘ, opened by the same listener as the summary's claims (wireClaims).
function info(id: string, text: string, label = 'What this means'): { button: string; panel: string } {
  return {
    button: `<button type="button" class="pf-i" data-claim aria-expanded="false" aria-controls="${id}" aria-label="${escapeHtml(label)}">ⓘ</button>`,
    panel: `<p class="figs" id="${id}" hidden>${escapeHtml(text)}</p>`,
  };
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

export function votes(funder: ProfileFunder): string {
  if (funder.bills.length === 0) {
    const lobbied = funder.lobbied_bill_count > 0 ? ` Lobbied on ${plural(funder.lobbied_bill_count, 'bill')}.` : '';
    return `<p class="xs mut pf-votes">No matching votes yet.${escapeHtml(lobbied)}</p>`;
  }
  const count = `Voted on ${funder.bills.length} of the ${plural(funder.lobbied_bill_count, 'bill')} it lobbied on`;
  return `<div class="pf-votes"><p class="xs">${escapeHtml(count)}</p>${funder.bills.map(billBlock).join('')}</div>`;
}

// One square per bill the funder lobbied on: filled when the member voted on it, hollow when they missed every vote on
// it, a dash when it never came to a vote they could cast. Lobbying shows a bill, not a side.
export function billSquares(funder: ProfileFunder): string {
  if (funder.lobbied_bill_count === 0) return '<span class="pf-sq"><span class="pf-sq-n">No lobbying found ›</span></span>';
  const voted = funder.bills.filter((bill) => bill.votes.some((vote) => vote.position !== 'not_voting')).length;
  const missed = funder.bills.length - voted;
  const never = Math.max(0, funder.lobbied_bill_count - funder.bills.length);
  const marks = [...Array<string>(voted).fill('on'), ...Array<string>(missed).fill('ms'), ...Array<string>(never).fill('nv')];
  const shown = marks.slice(0, SQUARES_SHOWN).map((mark) => `<i class="${mark}"></i>`).join('');
  const more = marks.length > SQUARES_SHOWN ? `<span class="pf-sq-more">+${marks.length - SQUARES_SHOWN}</span>` : '';
  const spoken = `Voted on ${voted} of the ${plural(funder.lobbied_bill_count, 'bill')} it lobbied on` +
    (missed > 0 ? `, missed every vote on ${missed}` : '');
  return `<span class="pf-sq" role="img" aria-label="${escapeHtml(spoken)}">${shown}${more}` +
    `<span class="pf-sq-n" aria-hidden="true">${voted} of ${funder.lobbied_bill_count} ›</span></span>`;
}

function funderTop(name: string, cents: number, tag = ''): string {
  return `<span class="pf-fr-top"><span class="pf-fr-n">${escapeHtml(name)}${tag}</span><b>${escapeHtml(money(cents))}</b></span>`;
}

function giftsList(gifts: string, count: number): string {
  return `<p class="xs mut">${plural(count, 'filed gift')}</p>${gifts}`;
}

// A conduit row keeps its donor-bloc bar in view and has no squares: it lobbies on nothing itself.
function funderRow(funder: ProfileFunder): string {
  if (funder.donor_count !== null) {
    return `<section class="pf-fr">${funderTop(funder.name, funder.amount_cents, '<span class="pf-tag">Conduit</span>')}` +
      `${donorBlocs(funder)}<details class="pf-more"><summary class="xs">${plural(funder.gift_count, 'filed gift')} ›</summary>` +
      `${giftLines(funder.gifts.map(giftLine), funder.committee_id)}</details></section>`;
  }
  return `<details class="pf-fr"><summary>${funderTop(funder.name, funder.amount_cents)}${billSquares(funder)}</summary>` +
    `<div class="pf-fr-in">${votes(funder)}${giftsList(giftLines(funder.gifts.map(giftLine), funder.committee_id), funder.gift_count)}</div></details>`;
}

export function allButton(count: number, shown: number): string {
  return count > shown ? `<button type="button" class="pf-t" id="funders-all">All ${count} funders ›</button>` : '';
}

export const NO_RECEIPTS = '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member yet.</p>';

export function funderList(screen: ProfileScreen, shown: number): string {
  if (screen.funders.length === 0) return NO_RECEIPTS;
  const rows = screen.funders.slice(0, shown);
  const key = info('pf-sq-i', 'A lobbying filing says a funder lobbied on a bill, not which side it took. ' +
    'Filled: they voted on it. Hollow: they missed every vote on it. Dash: it never came to a vote they could cast.',
  'What the squares mean');
  const keyLine = rows.some((funder) => funder.donor_count === null && funder.lobbied_bill_count > 0)
    ? '<p class="pf-lg"><span aria-hidden="true">■</span> voted · <span aria-hidden="true">□</span> missed · ' +
      `<span aria-hidden="true">▬</span> not voted · Bills, not sides${key.button}</p>${key.panel}`
    : '';
  return rows.map(funderRow).join('') + keyLine + allButton(screen.funders.length, shown);
}

function careerGiftLine(gift: ProfileCareerGift): string {
  const image = gift.image_number === null
    ? 'image not filed'
    : link(filingLink(gift.image_number), `image ${gift.image_number}`);
  return `<div class="fid"><span class="pf-fid-s">${escapeHtml(shortDate(gift.contribution_date))} · ${escapeHtml(money(gift.amount_cents))} · ${escapeHtml(cycleName(gift.cycle))} · ${earmarkNote(gift)}</span> ` +
    `<span class="pf-fid-s">FEC row ${escapeHtml(gift.source_id)} ·</span> <span class="pf-fid-s">${image}</span></div>`;
}

function careerFunderRow(funder: ProfileCareerFunder): string {
  const years = funder.first_cycle === funder.last_cycle
    ? cycleName(funder.first_cycle)
    : `${funder.first_cycle - 1}–${String(funder.last_cycle).slice(2)}`;
  return `<details class="pf-fr"><summary>${funderTop(funder.name, funder.amount_cents)}` +
    `<span class="pf-sq"><span class="pf-sq-n">${plural(funder.gift_count, 'gift')}, ${escapeHtml(years)} ›</span></span></summary>` +
    `<div class="pf-fr-in">${giftLines(funder.gifts.map(careerGiftLine), funder.committee_id)}</div></details>`;
}

export function careerFunderList(allCycles: ProfileAllCycles, shown: number): string {
  if (allCycles.funders.length === 0) {
    return '<p class="stamp grey">No receipts yet</p><p class="sm mut">No committee has a filed gift to this member in any race.</p>';
  }
  const cut = allCycles.funder_count > allCycles.funders.length && allCycles.funders.length <= shown
    ? `<p class="pf-lg">The ${allCycles.funders.length} biggest of ${allCycles.funder_count} committees that gave.</p>`
    : '';
  return allCycles.funders.slice(0, shown).map(careerFunderRow).join('') +
    '<p class="pf-lg">Lobbying and votes beside each funder are on This term.</p>' +
    allButton(allCycles.funders.length, shown) + cut;
}
