import { describe, expect, test } from 'vitest';
import type { RollCallLine, VotesScreen } from './screens.generated';
import { renderVotes, totalsLine } from './votes';

// Placeholder roll calls, not real votes.
const passage: RollCallLine = {
  congress: 119,
  session: 2,
  chamber: 'H',
  roll_number: 2,
  vote_date: '2026-01-07',
  question: 'On Passage',
  result: 'Passed',
  legis_num: 'H R 9999',
  description: 'Placeholder <Act>',
  yea: 2,
  nay: 1,
  present: 0,
  not_voting: 0,
  by_party: [
    { party: 'D', yea: 1, nay: 1, present: 0, not_voting: 0 },
    { party: 'R', yea: 1, nay: 0, present: 0, not_voting: 0 },
  ],
  source_url: 'https://clerk.house.gov/evs/2026/roll002.xml',
};

const quorum: RollCallLine = {
  ...passage,
  roll_number: 1,
  vote_date: '2026-01-06',
  question: 'Call of the House',
  result: null,
  legis_num: null,
  description: null,
  by_party: [],
  source_url: 'https://clerk.house.gov/evs/2026/roll001.xml',
};

const screen: VotesScreen = { schema: 'votes/1', filed_thru: '2026-01-07', roll_calls: [passage, quorum] };

describe('renderVotes', () => {
  const html = renderVotes(screen);

  test('shows each roll call with its measure, result and file totals', () => {
    expect(html).toContain('Roll 2 · 01/07/2026 · H R 9999');
    expect(html).toContain('<b>Placeholder &#60;Act&#62;</b><br />On Passage: Passed<br />2 yea, 1 nay, 0 present, 0 not voting');
  });

  test('splits by party and links the Clerk file', () => {
    expect(html).toContain('By party: D 1 yea, 1 nay · R 1 yea, 0 nay');
    expect(html).toContain('<a href="https://clerk.house.gov/evs/2026/roll002.xml">Clerk\'s vote file</a>');
  });

  test('a quorum call has no measure, no result and no party line', () => {
    expect(html).toContain('Roll 1 · 01/06/2026</p><p>Call of the House<br />');
    expect(html.match(/By party/g)).toHaveLength(1);
  });

  test('is labeled a preview and dated', () => {
    expect(html).toContain('<h1>Votes: preview</h1>');
    expect(html).toContain('VOTED THRU 01/07/2026');
  });

  test('an empty list shows a dash', () => {
    expect(renderVotes({ schema: 'votes/1', filed_thru: null, roll_calls: [] })).toContain('<li>—</li>');
  });
});

describe('totalsLine', () => {
  test('a file with no totals by vote shows dashes, not zeros', () => {
    expect(totalsLine({ ...passage, yea: null, nay: null, present: null, not_voting: null }))
      .toBe('— yea, — nay, — present, — not voting');
  });
});
