import { describe, expect, test } from 'vitest';
import { tallyOf } from './chamber-dots';
import { hr1Votes } from './hr1';

describe('the H.R. 1 teaching record', () => {
  test('carries the five verified roll calls with their real tallies', () => {
    expect(tallyOf(hr1Votes('prev-question').votes)).toMatchObject({ yea: 213, nay: 211 });
    expect(tallyOf(hr1Votes('rule').votes)).toMatchObject({ yea: 217, nay: 212 });
    expect(tallyOf(hr1Votes('recommit').votes)).toMatchObject({ yea: 212, nay: 216 });
    expect(tallyOf(hr1Votes('house-passage').votes)).toMatchObject({ yea: 215, nay: 214 });
    expect(tallyOf(hr1Votes('senate-passage').votes)).toMatchObject({ yea: 50, nay: 50 });
    expect(hr1Votes('senate-passage').chamber).toBe('senate');
    expect(tallyOf(hr1Votes('cloture-hr5371').votes)).toMatchObject({ yea: 55, nay: 45 });
    expect(hr1Votes('house-passage').votes.length).toBe(432);
  });
});
