// HTML for the hidden votes preview: the newest House roll calls, first slice of the votes step.
// Pure string builders so the tests can read the markup without a browser.

import { number } from './format';
import { escapeHtml, shortDate } from './member-receipt';
import type { PartyTally, RollCallLine, VotesScreen } from './screens.generated';

const DASH = '—';

function count(value: number | null): string {
  return value === null ? DASH : number(value);
}

export function totalsLine(line: RollCallLine): string {
  return `${count(line.yea)} yea, ${count(line.nay)} nay, ${count(line.present)} present, ` +
    `${count(line.not_voting)} not voting`;
}

function partyLine(tally: PartyTally): string {
  return `${escapeHtml(tally.party)} ${number(tally.yea)} yea, ${number(tally.nay)} nay`;
}

function rollCallItem(line: RollCallLine): string {
  const measure = line.legis_num ? ` · ${escapeHtml(line.legis_num)}` : '';
  const title = line.description ? `<b>${escapeHtml(line.description)}</b><br />` : '';
  const result = line.result ? `: ${escapeHtml(line.result)}` : '';
  const parties = line.by_party.map(partyLine).join(' · ');
  return `<li><p class="receipt-about">Roll ${number(line.roll_number)} · ${shortDate(line.vote_date)}${measure}</p>` +
    `<p>${title}${escapeHtml(line.question)}${result}<br />${totalsLine(line)}</p>` +
    (parties ? `<p class="receipt-about">By party: ${parties}</p>` : '') +
    `<p class="receipt-about"><a href="${escapeHtml(line.source_url)}">Clerk's vote file</a></p></li>`;
}

export function renderVotes(screen: VotesScreen): string {
  return [
    '<h1>Votes: preview</h1>',
    '<p class="receipt-about">A hidden page for checking the votes build as it goes. Not the finished design, ' +
      'and not yet the bills you will swipe. Those need bill details, lobbying and the published swipe rule.</p>',
    `<h2>Newest House roll calls (${number(screen.roll_calls.length)})</h2>`,
    '<p class="receipt-about">Totals are the ones the Clerk prints. The party split counts each member\'s ' +
      'recorded vote; Aye counts as yea and No as nay.</p>',
    `<ol class="vote-list">${screen.roll_calls.map(rollCallItem).join('') || `<li>${DASH}</li>`}</ol>`,
    `<p class="receipt-about">VOTED THRU ${shortDate(screen.filed_thru)}</p>`,
    '<p class="receipt-about">Votes: Office of the Clerk, U.S. House of Representatives (clerk.house.gov). ' +
      'The Senate joins next.</p>',
  ].join('\n');
}
