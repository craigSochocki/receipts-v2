// HTML for the hidden preview page: what the incoming Congress step has unlocked so far.
// Pure string builders so the tests can read the markup without a browser.

import { money, number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { PreviewScreen, RaceCount, RaceLine, SenatorMoney } from './screens.generated';

const DASH = '—';
const HOUSE_SAMPLE = 10;
const CHAMBERS: Record<string, string> = { H: 'House', S: 'Senate' };

function chamberName(code: string): string {
  return CHAMBERS[code] ?? code;
}

export function pacShare(senator: SenatorMoney): string {
  if (senator.raised_cents === null || senator.raised_cents <= 0) return DASH;
  return `${(Math.round((senator.pac_cents * 1000) / senator.raised_cents) / 10).toFixed(1)}%`;
}

function countLine(count: RaceCount): string {
  return `<li>${chamberName(count.chamber)}: ${number(count.decided)} of ${number(count.races)} races called, ` +
    `${number(count.still_open)} still open</li>`;
}

function raceLine(race: RaceLine): string {
  const who = race.winner === null
    ? `${escapeHtml(race.status)}${race.reason ? `, ${escapeHtml(race.reason)}` : ''}`
    : `${escapeHtml(race.winner)}${race.party ? ` (${escapeHtml(race.party)})` : ''}`;
  return `<li>${escapeHtml(race.title)}: ${who}</li>`;
}

function senatorLine(senator: SenatorMoney): string {
  const name = escapeHtml(senator.display_name ?? senator.candidate_id);
  const link = `/receipts/member?id=${encodeURIComponent(senator.candidate_id)}`;
  const raised = senator.raised_cents === null ? DASH : money(senator.raised_cents);
  return `<li><a href="${link}">${name}</a>, ${escapeHtml(senator.state)}` +
    `${senator.party ? `, ${escapeHtml(senator.party)}` : ''}: <b>${pacShare(senator)}</b> from PACs ` +
    `(${money(senator.pac_cents)} of ${raised}; corporate PACs ${money(senator.corporate_pac_cents)})</li>`;
}

export function renderPreview(screen: PreviewScreen): string {
  const open = screen.races.filter((race) => race.winner === null);
  const senate = screen.races.filter((race) => race.winner !== null && race.chamber === 'S');
  const house = screen.races.filter((race) => race.winner !== null && race.chamber === 'H');
  const moreHouse = house.length - HOUSE_SAMPLE;
  const roster = ['S', 'H'].map((chamber) => {
    const lines = screen.roster.filter((line) => line.chamber === chamber);
    const parts = lines.map((line) => `${escapeHtml(line.party)} ${number(line.members)}`).join(' · ');
    return `<li>${chamberName(chamber)}: ${parts || DASH}</li>`;
  });
  return [
    '<h1>Incoming Congress: preview</h1>',
    '<p class="receipt-about">A hidden page for checking the build as it goes. Not the finished design.</p>',
    '<h2>Who won</h2>',
    "<p class=\"receipt-about\">Call the Map's calls, unofficial until each state certifies.</p>",
    `<ul>${screen.race_counts.map(countLine).join('')}</ul>`,
    `<h3>Still open (${number(open.length)})</h3>`,
    `<ul>${open.map(raceLine).join('') || `<li>${DASH}</li>`}</ul>`,
    `<h3>Senate winners (${number(senate.length)})</h3>`,
    `<ul>${senate.map(raceLine).join('') || `<li>${DASH}</li>`}</ul>`,
    `<h3>House winners, first ${number(Math.min(HOUSE_SAMPLE, house.length))}</h3>`,
    `<ul>${house.slice(0, HOUSE_SAMPLE).map(raceLine).join('') || `<li>${DASH}</li>`}</ul>`,
    moreHouse > 0 ? `<p class="receipt-about">And ${number(moreHouse)} more.</p>` : '',
    '<h2>Serving now</h2>',
    `<p class="receipt-about">The 119th Congress on ${shortDate(screen.roster_as_of)}. ` +
      'The incoming 120th comes once seats per Congress are built.</p>',
    `<ul>${roster.join('')}</ul>`,
    '<h2>Senate money</h2>',
    '<p class="receipt-about">Senators serving now, ordered by the share of their money raised that came from PACs. ' +
      'A preview order, not the Clean mark. PACs here are all PACs (FEC committee types N, Q, V and W); ' +
      'party committees and other campaigns are left out. Corporate PACs are the part sponsored by a corporation. ' +
      'Each name opens the member page with its filings.</p>',
    `<ol>${screen.senators.map(senatorLine).join('') || `<li>${DASH}</li>`}</ol>`,
    `<p class="receipt-about">FILED THRU ${shortDate(screen.filed_thru)}</p>`,
    '<p class="receipt-about">Results: Call the Map (callthemap.com/results) and civicAPI (civicapi.org), ' +
      'compiled from state and county election offices. Roster: the congress-legislators project. Money: FEC filings.</p>',
  ].join('\n');
}
