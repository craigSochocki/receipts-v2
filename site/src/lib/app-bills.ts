// Explore's Bills tab (SPEC.md, Tab: Bills). Two views. Decided lists the bills on the swipe list (a counted final vote and
// a funder who lobbied): the votes, what it does, who lobbied and how each money group voted. "Who got their way?" waits
// for poll support and each funder's stated position, which are not in the record yet. Upcoming waits for the floor
// schedule's forecasts. Pure builders.

import { escapeHtml, shortDate } from './member-receipt';
import type { CountedRollCall, RollCallsScreen, SwipeCard } from './screens.generated';
import { piles } from './story-votes';

export type BillsView = 'upcoming' | 'decided';

const SHOWN_FILINGS = 3;

export const UPCOMING_EMPTY =
  'Forecasts of the votes ahead come once the House and Senate floor schedules are part of the record. ' +
  'Nothing here is guessed in the meantime.';

export const DECIDED_NOTE =
  '"Who got their way?" compares what voters wanted with what funders lobbied for. Poll support and each funder\'s ' +
  'position are not in the record yet, so this lists the decided bills and the votes behind them.';

function title(card: SwipeCard): string {
  return card.card_kind === 'amendment' ? `Amendment to ${card.short_title ?? card.title}` : card.short_title ?? card.title;
}

function link(url: string, label: string): string {
  return url.startsWith('https://') ? `<a class="lnk" href="${escapeHtml(url)}" rel="noopener">${escapeHtml(label)}</a>` : escapeHtml(label);
}

function voteLine(card: SwipeCard, byKey: Map<string, CountedRollCall>): string {
  return card.rolls.map((roll) => {
    const full = byKey.get(roll.roll);
    const chamber = roll.chamber === 'H' ? 'House' : 'Senate';
    const source = full === undefined ? '' : ` · ${link(full.source_url, `roll call ${full.roll_number}`)}`;
    const result = full?.result == null ? '' : ` · ${escapeHtml(full.result)}`;
    return `<div class="xs mut">${chamber} ${roll.yea}–${roll.nay}${result}${source}</div>`;
  }).join('');
}

function funderLines(card: SwipeCard): string {
  return card.funders.map((funder) => {
    const filings = funder.filings.slice(0, SHOWN_FILINGS).map((url, i) => link(url, `Filing ${i + 1}`)).join(' · ');
    return `<div class="xs">${escapeHtml(funder.client_name)} <span class="mut">${filings}</span></div>`;
  }).join('');
}

function billRow(card: SwipeCard, byKey: Map<string, CountedRollCall>): string {
  const what = card.card_kind === 'amendment' && card.amendment_purpose !== null
    ? escapeHtml(card.amendment_purpose)
    : card.summary_first_sentence === null ? '' : escapeHtml(card.summary_first_sentence);
  return `<details class="bill"><summary><span>${escapeHtml(title(card))}</span>` +
    `<span class="xs mut">${escapeHtml(shortDate(card.last_vote_date))}</span></summary>` +
    `${what === '' ? '' : `<p class="sm">${what}</p>`}${voteLine(card, byKey)}` +
    `<p class="kick">Who lobbied on it</p>${funderLines(card)}` +
    `<p class="kick">How each money group voted</p>${piles(card)}` +
    `<p class="sm">${link(card.congressgov_url, 'Read the bill on Congress.gov ›')}</p></details>`;
}

export function renderBills(view: BillsView, cards: SwipeCard[], rolls: RollCallsScreen | null): string {
  const toggle = (['upcoming', 'decided'] as const).map((name) =>
    `<button type="button" class="lnk" data-view="${name}" aria-pressed="${name === view}">${name === 'upcoming' ? 'Upcoming' : 'Decided'}</button>`,
  ).join(' · ');
  if (view === 'upcoming') return `<p class="sm">${toggle}</p><p class="sm mut">${escapeHtml(UPCOMING_EMPTY)}</p>`;
  const byKey = new Map((rolls?.roll_calls ?? []).map((roll) => [roll.roll, roll]));
  const rows = [...cards].sort((a, b) => a.rank - b.rank).map((card) => billRow(card, byKey)).join('');
  return `<p class="sm">${toggle}</p><p class="xs mut">${escapeHtml(DECIDED_NOTE)}</p>` +
    (cards.length === 0 ? '<p class="sm mut">No decided bills on the list yet. They fill in as lobbying filings are published.</p>' : rows);
}
