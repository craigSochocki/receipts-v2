// Explore's Bills tab (SPEC.md, Tab: Bills). Two views. Decided lists the bills on the swipe list (a counted final vote and
// a funder who lobbied): the votes, what it does, who lobbied and how each money group voted. "Who got their way?" waits
// for poll support and each funder's stated position, which are not in the record yet. Upcoming lists what the House has
// scheduled for this week and later; forecasts of those votes are not in the record yet. Pure builders.

import { cardTitle, plainTitle } from './bill-title';
import { escapeHtml, shortDate } from './member-receipt';
import type { CountedRollCall, RollCallsScreen, SwipeCard, UpcomingItem, UpcomingScreen } from './screens.generated';
import { piles } from './story-votes';

export type BillsView = 'upcoming' | 'decided';

const SHOWN_FILINGS = 3;

export const UPCOMING_NOTE =
  "From the House's own weekly schedule. A listed bill may still be pulled or delayed. The Senate posts no schedule " +
  'file, so its votes are not here, and forecasts of these votes are not in the record yet.';

export const UPCOMING_UNPUBLISHED = 'The House schedule did not load. If it is new here, it appears after the next nightly run.';

// How the House sorts its schedule, in plain words. A bill under suspension of the rules needs two-thirds to pass.
const HOW: Record<string, string> = {
  rule: 'Debated under a rule. Passing takes a majority.',
  suspension: 'On the fast track (suspension of the rules). Passing takes two-thirds.',
  may_be_considered: 'May come up this week.',
};

export const DECIDED_NOTE =
  '"Who got their way?" compares what voters wanted with what funders lobbied for. Poll support and each funder\'s ' +
  'position are not in the record yet, so this lists the decided bills and the votes behind them.';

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
  return `<details class="bill"><summary><span>${escapeHtml(cardTitle(card))}</span>` +
    `<span class="xs mut">${escapeHtml(shortDate(card.last_vote_date))}</span></summary>` +
    `${what === '' ? '' : `<p class="sm">${what}</p>`}${voteLine(card, byKey)}` +
    `<p class="kick">Who lobbied on it</p>${funderLines(card)}` +
    `<p class="kick">How each money group voted</p>${piles(card)}` +
    `<p class="sm">${link(card.congressgov_url, 'Read the bill on Congress.gov ›')}</p></details>`;
}

function itemTitle(item: UpcomingItem): string {
  return item.short_title ?? (item.title === null ? item.floor_text : plainTitle(item.title));
}

function sponsorLine(item: UpcomingItem): string {
  if (item.sponsor_name === null) return '';
  const from = [item.sponsor_party?.charAt(0), item.sponsor_state].filter(Boolean).join('-');
  const others = item.cosponsor_count === null ? '' : ` · ${item.cosponsor_count} cosponsor${item.cosponsor_count === 1 ? '' : 's'}`;
  return `<div class="xs">Sponsor: ${escapeHtml(item.sponsor_name)}${from === '' ? '' : ` (${escapeHtml(from)})`}${others}</div>`;
}

function upcomingRow(item: UpcomingItem): string {
  const noSummary = item.bill_key === null ? '' : '<p class="sm mut">No official summary has been published yet.</p>';
  const what = item.summary_first_sentence === null ? noSummary : `<p class="sm">${escapeHtml(item.summary_first_sentence)}</p>`;
  const action = item.latest_action === null ? '' :
    `<div class="xs mut">Latest action, ${escapeHtml(shortDate(item.latest_action_on))}: ${escapeHtml(item.latest_action)}</div>`;
  const bill = item.congressgov_url === null ? '' : `${link(item.congressgov_url, 'Read the bill on Congress.gov ›')} · `;
  return `<details class="bill"><summary><span>${escapeHtml(itemTitle(item))}</span>` +
    `<span class="xs mut">${escapeHtml(item.legis_num)}</span></summary>${what}${sponsorLine(item)}` +
    `<div class="xs">${escapeHtml(HOW[item.category] ?? '')}</div>${action}` +
    `<p class="sm">${bill}${link(item.source_url, 'House schedule file ›')}</p></details>`;
}

// today is YYYY-MM-DD. A week is over once its Sunday has passed, even if the published file is older than that.
function weekIsOver(weekDate: string, today: string): boolean {
  const nextMonday = new Date(`${weekDate}T00:00:00Z`);
  nextMonday.setUTCDate(nextMonday.getUTCDate() + 7);
  return nextMonday.toISOString().slice(0, 10) <= today;
}

export function renderUpcoming(screen: UpcomingScreen | null, today: string): string {
  if (screen === null) return `<p class="sm mut">${escapeHtml(UPCOMING_UNPUBLISHED)}</p>`;
  const items = screen.items.filter((item) => !weekIsOver(item.week_date, today));
  const note = `<p class="xs mut">${escapeHtml(UPCOMING_NOTE)}</p>`;
  if (items.length === 0) {
    const last = screen.filed_thru === null ? '' :
      ` The last week it posted bills for began ${escapeHtml(shortDate(screen.filed_thru))}.`;
    return `<p class="sm">No House votes are scheduled right now.${last} New bills show here the morning after the House posts them.</p>${note}`;
  }
  const weeks = [...new Set(items.map((item) => item.week_date))];
  return note + weeks.map((week) =>
    `<p class="kick">Week of ${escapeHtml(shortDate(week))}</p>` +
    items.filter((item) => item.week_date === week).map(upcomingRow).join(''),
  ).join('');
}

export function renderBills(
  view: BillsView, cards: SwipeCard[], rolls: RollCallsScreen | null, upcoming: UpcomingScreen | null, today: string,
): string {
  const toggle = (['upcoming', 'decided'] as const).map((name) =>
    `<button type="button" class="lnk" data-view="${name}" aria-pressed="${name === view}">${name === 'upcoming' ? 'Upcoming' : 'Decided'}</button>`,
  ).join(' · ');
  if (view === 'upcoming') return `<p class="sm">${toggle}</p>${renderUpcoming(upcoming, today)}`;
  const byKey = new Map((rolls?.roll_calls ?? []).map((roll) => [roll.roll, roll]));
  const rows = [...cards].sort((a, b) => a.rank - b.rank).map((card) => billRow(card, byKey)).join('');
  return `<p class="sm">${toggle}</p><p class="xs mut">${escapeHtml(DECIDED_NOTE)}</p>` +
    (cards.length === 0 ? '<p class="sm mut">No decided bills on the list yet. They fill in as lobbying filings are published.</p>' : rows);
}
