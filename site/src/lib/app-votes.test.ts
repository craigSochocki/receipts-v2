import { describe, expect, test } from 'vitest';
import { PAGE_SIZE, renderAppVotes } from './app-votes';
import type { CountedRollCall, MemberVotesScreen, RollCallsScreen } from './screens.generated';

// Placeholder bills and members, not real votes.
function roll(number: number, extra: Partial<CountedRollCall> = {}): CountedRollCall {
  return {
    roll: `119-2-H-${number}`, congress: 119, session: 2, chamber: 'H', roll_number: number, vote_date: '2026-01-07',
    question: 'On Passage', result: 'Passed', swipe_kind: 'passage', bill_key: '119-hr-9999', document: 'H R 9999',
    title: 'Placeholder <Act> of 2026', amendment_purpose: null, yea: 218, nay: 210, present: 0, not_voting: 4,
    source_url: `https://clerk.house.gov/evs/2026/roll${number}.xml`, by_party: [], ...extra,
  };
}

function screens(count: number): { votes: MemberVotesScreen; rolls: RollCallsScreen } {
  const list = Array.from({ length: count }, (_, index) => roll(count - index));
  return {
    rolls: { schema: 'roll-calls/1', filed_thru: '2026-01-07', roll_calls: list },
    votes: {
      schema: 'member-votes/1', candidate_id: 'H6XX01001', bioguide_id: 'P000001', filed_thru: '2026-01-07', procedural: [], funding: null,
      votes: list.map((item) => ({ roll: item.roll, position: 'yes' })),
    },
  };
}

describe('renderAppVotes', () => {
  test("shows each vote with the member's own position, the bill, the result and the roll call link", () => {
    const { votes, rolls } = screens(1);
    const html = renderAppVotes(votes, rolls);
    expect(html).toContain('H R 9999 · Placeholder &#60;Act&#62; of 2026');
    expect(html).toContain('Yes');
    expect(html).toContain('Passed · 218–210 · ');
    expect(html).toContain('<a href="https://clerk.house.gov/evs/2026/roll1.xml" rel="noopener">House roll call 1</a>');
    expect(html).toContain('01/07/2026');
  });

  test('says "Did not vote" for an absence and never reads it as a side', () => {
    const { votes, rolls } = screens(1);
    votes.votes[0] = { roll: '119-2-H-1', position: 'not_voting' };
    const html = renderAppVotes(votes, rolls);
    expect(html).toContain('Did not vote');
    expect(html).toContain('1 counted vote: 1 did not vote.');
  });

  test('summarizes the positions in a line', () => {
    const { votes, rolls } = screens(3);
    votes.votes[1] = { roll: votes.votes[1]?.roll ?? '', position: 'no' };
    expect(renderAppVotes(votes, rolls)).toContain('3 counted votes: 2 yes, 1 no.');
  });

  test("shows an amendment's purpose and kind", () => {
    const { votes, rolls } = screens(1);
    rolls.roll_calls[0] = roll(1, { swipe_kind: 'amendment', question: 'On the Amendment', amendment_purpose: 'To make a placeholder change.' });
    const html = renderAppVotes(votes, rolls);
    expect(html).toContain('To make a placeholder change.');
    expect(html).toContain('Amendment · On the Amendment');
  });

  test('pages the list and offers the next page', () => {
    const { votes, rolls } = screens(PAGE_SIZE + 5);
    const html = renderAppVotes(votes, rolls);
    expect(html.match(/class="lr vote/g)).toHaveLength(PAGE_SIZE);
    expect(html).toContain('Show 5 more');
    expect(renderAppVotes(votes, rolls, PAGE_SIZE * 2)).not.toContain('votes-more');
  });

  test('a member with no counted vote gets a plain line, not a zero', () => {
    const { votes, rolls } = screens(1);
    const html = renderAppVotes({ ...votes, votes: [], filed_thru: null }, rolls);
    expect(html).toContain('No counted votes in the record yet');
    expect(html).not.toContain('0 counted');
  });

  test('shows no tally, never "null", when the file prints no totals', () => {
    const { votes, rolls } = screens(1);
    rolls.roll_calls[0] = roll(1, { yea: null, nay: null, present: null, not_voting: null });
    const html = renderAppVotes(votes, rolls);
    expect(html).not.toContain('null');
    expect(html).toContain('Passed · <a href');
  });

  test('never links a source that is not https', () => {
    const { votes, rolls } = screens(1);
    rolls.roll_calls[0] = roll(1, { source_url: 'javascript:alert(1)' });
    const html = renderAppVotes(votes, rolls);
    expect(html).not.toContain('javascript:');
    expect(html).toContain('House roll call 1');
  });

  test('skips a vote whose roll call the shared file lacks instead of failing', () => {
    const { votes, rolls } = screens(2);
    rolls.roll_calls.pop();
    expect(renderAppVotes(votes, rolls).match(/class="lr vote/g)).toHaveLength(1);
  });
});
