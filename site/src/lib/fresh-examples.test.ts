import { describe, expect, test } from 'vitest';
import { FRESH_MATCHERS, freshLine, newestMatch } from './fresh-examples';
import type { RollCallLine, VotesScreen } from './screens.generated';

function roll(partial: Partial<RollCallLine>): RollCallLine {
  return {
    congress: 119, session: 1, chamber: 'H', roll_number: 1, vote_date: '2025-05-22',
    question: 'On Motion to Recommit', result: 'Failed', legis_num: 'H.R. 1', description: null,
    yea: 212, nay: 216, present: 0, not_voting: 4, by_party: [], source_url: 'https://example.com',
    ...partial,
  };
}

const screen: VotesScreen = {
  schema: 'votes/1',
  filed_thru: null,
  roll_calls: [
    roll({ roll_number: 144, vote_date: '2025-05-22' }),
    roll({ roll_number: 300, vote_date: '2025-11-03', legis_num: 'H.R. 99', yea: 200, nay: 220 }),
    roll({ roll_number: 301, vote_date: '2025-11-03', chamber: 'S' }),
    roll({ roll_number: 302, vote_date: '2025-12-01', question: 'On Passage', legis_num: 'H.R. 7', yea: 230, nay: 200, result: 'Passed' }),
  ],
};

describe('fresh examples', () => {
  test('the declared matchers are the plan\u2019s: passage, previous question, recommit', () => {
    expect(FRESH_MATCHERS['07h']).toEqual({ chamber: 'H', questionPrefix: 'On Motion to Recommit' });
    expect(FRESH_MATCHERS['06h']?.questionPrefix).toBe('On Ordering the Previous Question');
    expect(FRESH_MATCHERS['04']?.questionPrefix).toBe('On Passage');
    expect(FRESH_MATCHERS['07s']).toEqual({ chamber: 'S', questionPrefix: 'On the Cloture Motion' });
  });

  test('picks the newest match in the right chamber, by date then roll number', () => {
    const found = newestMatch(screen, FRESH_MATCHERS['07h'] as { chamber: 'H'; questionPrefix: string });
    expect(found?.roll_number).toBe(300);
    expect(newestMatch(screen, { chamber: 'S', questionPrefix: 'On Passage' })).toBeNull();
  });

  test('formats the line with the measure, the result and the tally', () => {
    expect(freshLine(screen.roll_calls[1] as RollCallLine)).toBe('H.R. 99: On Motion to Recommit — 2025-11-03, Failed, 200-220');
  });
});
