import { describe, expect, it } from 'vitest';
import type { RollCallLine } from '../screens.generated';
import { closestBrokenRanks, crossingLine, loyaltyLine, loyaltyPercent, newestMotion, partyLoyalty } from './real-votes';

// Made-up roll calls for the rule, not real votes.
const roll = (n: number, yea: number, nay: number, d: [number, number], r: [number, number], date = '2026-01-0' + n): RollCallLine => ({
  congress: 119, session: 2, chamber: 'H', roll_number: n, vote_date: date, question: 'On Passage', result: null,
  legis_num: null, description: null, yea, nay, present: 0, not_voting: 0, source_url: `https://example.invalid/${n}`,
  by_party: [
    { party: 'D', yea: d[0], nay: d[1], present: 0, not_voting: 0 },
    { party: 'R', yea: r[0], nay: r[1], present: 0, not_voting: 0 },
  ],
});

describe('closest vote where members broke ranks', () => {
  it('skips votes where both parties sided the same way, and votes with no one crossing', () => {
    expect(closestBrokenRanks([roll(1, 10, 9, [5, 4], [5, 5]), roll(2, 10, 9, [10, 0], [0, 9])])).toBeNull();
  });

  it('picks the smallest margin among split votes with crossers', () => {
    const best = closestBrokenRanks([roll(1, 12, 7, [10, 0], [2, 7]), roll(2, 10, 9, [9, 1], [1, 8])]);
    expect(best?.vote.roll_number).toBe(2);
    expect(best?.crossings).toEqual([{ party: 'D', crossed: 1 }, { party: 'R', crossed: 1 }]);
  });

  it('names one crosser in the singular', () => {
    expect(crossingLine({ party: 'R', crossed: 1 })).toBe('1 Republican voted against most of their party');
  });
});

describe('voting with the party', () => {
  it('counts the votes cast with each party majority, rounding the share down', () => {
    const lines = partyLoyalty([roll(1, 12, 7, [10, 0], [2, 7]), roll(2, 10, 9, [9, 1], [1, 8])]);
    expect(lines).toEqual([{ party: 'D', withParty: 19, cast: 20 }, { party: 'R', withParty: 15, cast: 18 }]);
    expect(loyaltyPercent(lines[1])).toBe(83);
  });

  it('counts no one as with a party split down the middle', () => {
    expect(partyLoyalty([roll(1, 6, 4, [3, 3], [3, 1])])[0]).toEqual({ party: 'D', withParty: 0, cast: 6 });
  });

  it('says what it counted', () => {
    expect(loyaltyLine([{ party: 'D', withParty: 9, cast: 10 }], 4)).toBe(
      "In the 4 roll calls in the latest published record, the share of yea and nay votes that went with most of the member's own party: Democrats 90%.",
    );
  });
});

describe('floor motions in the record', () => {
  it('finds the newest roll call on a motion', () => {
    const a = { ...roll(1, 5, 4, [1, 4], [4, 0], '2026-01-02'), question: 'On Motion to Table' };
    const b = { ...roll(2, 5, 4, [1, 4], [4, 0], '2026-01-05'), question: 'On Motion to Suspend the Rules and Pass' };
    const c = { ...roll(3, 6, 3, [1, 4], [5, 0], '2026-01-04'), question: 'On the Motion to Table' };
    expect(newestMotion([a, b, c], 'table')?.roll_number).toBe(3);
    expect(newestMotion([a, b, c], 'suspension')?.roll_number).toBe(2);
    expect(newestMotion([a, b, c], 'cloture')).toBeNull();
  });
});
