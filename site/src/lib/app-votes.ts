// The member page's Votes tab (votes plan, Task 13): the counted roll calls of the sitting Congress and the one
// before, newest first, each with the member's own position. Pure builders, so tests read the markup.

import { escapeHtml, shortDate } from './member-receipt';
import type { CountedRollCall, MemberVotesScreen, RollCallsScreen } from './screens.generated';

export const PAGE_SIZE = 25;

// A member's absence is shown as it is, never guessed into a side (votes plan, Global Constraints).
const POSITIONS: Record<string, string> = { yes: 'Yes', no: 'No', present: 'Present', not_voting: 'Did not vote' };

const KINDS: Record<string, string> = {
  passage: 'Passage',
  concur: "Agreeing to the other chamber's changes",
  conference_report: 'Conference report',
  veto_override: 'Veto override',
  amendment: 'Amendment',
};

const COUNTED = 'Counted votes: passage of a bill or joint resolution, conference reports, agreeing to the other ' +
  "chamber's changes, veto overrides and amendments. Procedural votes, nominations and simple resolutions are left out.";

function positionOf(code: string): string {
  return POSITIONS[code] ?? code;
}

// A roll call's file is the Clerk's or the Senate's own; anything but https is never linked.
function sourceLink(roll: CountedRollCall): string {
  const chamber = roll.chamber === 'H' ? 'House' : 'Senate';
  const label = `${chamber} roll call ${roll.roll_number}`;
  return roll.source_url.startsWith('https://')
    ? `<a href="${escapeHtml(roll.source_url)}" rel="noopener">${escapeHtml(label)}</a>`
    : escapeHtml(label);
}

function what(roll: CountedRollCall): string {
  const bill = [roll.document, roll.title].filter((part): part is string => part !== null && part !== '').join(' · ');
  return roll.amendment_purpose === null ? bill : `${bill}${bill === '' ? '' : ' · '}${roll.amendment_purpose}`;
}

function voteRow(roll: CountedRollCall, position: string): string {
  // A file that prints no totals leaves them null; the row then shows no tally rather than "null–null".
  const tally = roll.yea === null || roll.nay === null ? '' : `${roll.yea}–${roll.nay} · `;
  const result = roll.result === null ? '' : `${escapeHtml(roll.result)} · `;
  return `<div class="lr vote ${escapeHtml(position)}"><div class="ln"><span>${escapeHtml(what(roll) || roll.question)}</span>` +
    `<span>${escapeHtml(positionOf(position))}</span></div>` +
    `<div class="xs mut">${escapeHtml(KINDS[roll.swipe_kind] ?? roll.swipe_kind)} · ${escapeHtml(roll.question)}</div>` +
    `<div class="xs mut">${escapeHtml(shortDate(roll.vote_date))} · ${result}${escapeHtml(tally)}${sourceLink(roll)}</div></div>`;
}

function summary(votes: MemberVotesScreen['votes']): string {
  const counts = new Map<string, number>();
  for (const vote of votes) counts.set(vote.position, (counts.get(vote.position) ?? 0) + 1);
  const parts = ['yes', 'no', 'present', 'not_voting']
    .filter((code) => counts.has(code))
    .map((code) => `${counts.get(code)} ${positionOf(code).toLowerCase()}`);
  return `${votes.length} counted ${votes.length === 1 ? 'vote' : 'votes'}: ${parts.join(', ')}.`;
}

// The first `shown` votes, newest first. A vote whose roll call the shared file lacks is skipped, and counted.
export function renderAppVotes(votes: MemberVotesScreen, rolls: RollCallsScreen, shown = PAGE_SIZE): string {
  if (votes.votes.length === 0) {
    return '<p class="sm mut">No counted votes in the record yet for this member.</p>' + `<p class="xs mut">${escapeHtml(COUNTED)}</p>`;
  }
  const byKey = new Map(rolls.roll_calls.map((roll) => [roll.roll, roll]));
  const rows = votes.votes.slice(0, shown).flatMap((vote) => {
    const roll = byKey.get(vote.roll);
    return roll === undefined ? [] : [voteRow(roll, vote.position)];
  });
  const more = votes.votes.length - shown;
  return `<p class="kick">${escapeHtml(summary(votes.votes))}</p>` +
    `<p class="xs mut">${escapeHtml(COUNTED)}</p>` +
    `<div class="ledger">${rows.join('')}</div>` +
    (more > 0 ? `<button type="button" class="lnk" id="votes-more" data-shown="${shown + PAGE_SIZE}">Show ${Math.min(PAGE_SIZE, more)} more</button>` : '') +
    `<p class="xs mut">Filed thru ${escapeHtml(shortDate(votes.filed_thru))} · Each row links to the roll call file the House Clerk or the Senate published.</p>`;
}
