import { describe, expect, test } from 'vitest';
import { pathSteps, STANDARD_PATH } from './bill-path';
import { chartSummary, dotClass, partySplit, placeDots, revealStepMs, sortedVotes, tallyOf, tallyText, thresholdCount, thresholdLabel, thresholdSpoke, type MemberVote } from './chamber-dots';

const votes: MemberVote[] = [
  { name: 'B', party: 'Republican', vote: 'nay' },
  { name: 'A', party: 'Democrat', vote: 'yea' },
  { name: 'C', party: 'Democrat', vote: 'yea' },
  { name: 'D', party: 'Republican', vote: 'present' },
  { name: 'E', party: 'Republican', vote: 'not-voting' },
];

describe('ChamberDots logic', () => {
  test('tallies by vote value', () => {
    expect(tallyOf(votes)).toEqual({ yea: 2, nay: 1, present: 1, notVoting: 1, voting: 4 });
  });

  test('thresholds: majority and two-thirds of those voting, sixty flat', () => {
    const tally = tallyOf(votes);
    expect(thresholdCount('majority', tally)).toBe(3);
    expect(thresholdCount('two-thirds', tally)).toBe(3);
    expect(thresholdCount('sixty', tally)).toBe(60);
    expect(thresholdCount(null, tally)).toBeNull();
    expect(thresholdLabel('sixty', tally)).toBe('60 to end debate');
  });

  test('dots sort yea first so the threshold line splits the arc', () => {
    expect(sortedVotes(votes).map((v) => v.name)).toEqual(['A', 'C', 'B', 'D', 'E']);
  });

  test('hidden dots are all grey; revealed dots fill yea solid and nay hollow in party colors', () => {
    expect(dotClass(votes[1] as MemberVote, 'hidden')).toBe('dot-grey');
    expect(dotClass(votes[1] as MemberVote, 'revealed')).toBe('seat-dem');
    expect(dotClass(votes[0] as MemberVote, 'revealed')).toBe('seat-rep hollow');
    expect(dotClass(votes[4] as MemberVote, 'revealed')).toBe('seat-empty');
  });

  test('placement gives every vote a point and a class', () => {
    const placed = placeDots(votes, 'hidden');
    expect(placed.length).toBe(5);
    expect(placed.every((d) => d.className === 'dot-grey')).toBe(true);
    expect(new Set(placed.map((d) => `${d.point.x},${d.point.y}`)).size).toBe(5);
  });

  test('the tally hides until the reveal, then shows the outcome and the count', () => {
    const tally = tallyOf(votes);
    expect(tallyText(tally, 'hidden')).toBe('? - ?');
    expect(tallyText(tally, 'revealed', 'FAILED')).toBe('FAILED 2-1');
  });

  test('the threshold spoke stands at the angle of the seat where the count is reached', () => {
    // Five seats: the sorted seats at the top of the arc are vertical, and a majority of the
    // four voting is 3, so the spoke between the third and fourth seats points straight up.
    const tally = tallyOf(votes);
    const spoke = thresholdSpoke('majority', tally, 5);
    expect(spoke).not.toBeNull();
    expect(spoke?.x1).toBe(100);
    expect(spoke?.x2).toBe(100);
    expect(spoke !== null && spoke.y1 > spoke.y2).toBe(true);
    // The spoke runs from the bowl to past the arc: its ends sit at the spoke radii from the
    // arc's center at (100, 100).
    expect(spoke !== null && Math.hypot(spoke.x1 - 100, spoke.y1 - 100)).toBeCloseTo(30, 0);
    expect(spoke !== null && Math.hypot(spoke.x2 - 100, spoke.y2 - 100)).toBeCloseTo(98, 0);
    expect(thresholdSpoke(null, tally, 5)).toBeNull();
    expect(thresholdSpoke('majority', tally, 0)).toBeNull();
  });

  test('a threshold past the last seat borrows that seat’s angle', () => {
    // Sixty of five seats: the count is never reached inside the arc, so the spoke takes the
    // last seat's direction — the far right end of the arc, level with the center.
    const tally = tallyOf(votes);
    const spoke = thresholdSpoke('sixty', tally, 5);
    expect(spoke?.y1).toBe(100);
    expect(spoke?.y2).toBe(100);
    expect(spoke !== null && spoke.x2 > spoke.x1).toBe(true);
  });

  test('the spoke leans with the count: a quarter of the seats puts it up the left side', () => {
    // 100 seats, only 51 voting: a majority is 26, about a quarter of the way around the arc
    // from the left end, so the spoke points up and to the left of the center.
    const senate: MemberVote[] = [
      ...Array.from({ length: 51 }, (_, i) => ({ name: `Y${i}`, party: 'Democrat', vote: 'yea' as const })),
      ...Array.from({ length: 49 }, (_, i) => ({ name: `N${i}`, party: 'Republican', vote: 'not-voting' as const })),
    ];
    const spoke = thresholdSpoke('majority', tallyOf(senate), 100);
    expect(spoke).not.toBeNull();
    expect(spoke !== null && spoke.x2 < 100 && spoke.y2 < 100).toBe(true);
    expect(spoke !== null && Math.hypot(spoke.x2 - 100, spoke.y2 - 100)).toBeCloseTo(98, 0);
  });
});

describe('chart text alternatives', () => {
  test('the party split counts every vote value, Democrats first', () => {
    expect(partySplit(votes)).toEqual([
      { party: 'Democrat', yea: 2, nay: 0, present: 0, notVoting: 0 },
      { party: 'Republican', yea: 0, nay: 1, present: 1, notVoting: 1 },
    ]);
  });

  test('before the reveal the summary names the vote and hides its result', () => {
    const summary = chartSummary(
      { chamber: 'house', label: 'On Passage of the Bill', date: 'May 22, 2025', votes, threshold: 'majority', outcome: 'PASSED' },
      'hidden',
    );
    expect(summary).toBe('House. On Passage of the Bill, May 22, 2025. The result is hidden until you guess.');
    expect(summary).not.toContain('2 to 1');
    expect(summary).not.toContain('Passed');
  });

  test('after the reveal the summary gives the outcome, the split, and the threshold', () => {
    const summary = chartSummary(
      { chamber: 'house', label: 'On Passage of the Bill', date: 'May 22, 2025', votes, threshold: 'majority', outcome: 'PASSED' },
      'revealed',
    );
    expect(summary).toBe(
      'House. On Passage of the Bill, May 22, 2025. Passed 2 to 1. ' +
        'Democrats voted 2 yes, 0 no. Republicans voted 0 yes, 1 no, 1 present, 1 not voting. ' +
        'The threshold was 3 for a majority.',
    );
  });

  test('a date already inside the label is not repeated', () => {
    const summary = chartSummary(
      { chamber: 'senate', label: 'Senate passage of H.R. 1, July 1, 2025', date: 'July 1, 2025', votes, threshold: 'sixty', outcome: 'REJECTED' },
      'hidden',
    );
    expect(summary).toBe('Senate. Senate passage of H.R. 1, July 1, 2025. The result is hidden until you guess.');
  });
});

describe('reveal pacing', () => {
  test('staggers by the full step when no reduced-motion preference is readable', () => {
    // No window in the test environment: the no-preference default applies. The browser path
    // returns 0 under prefers-reduced-motion, so every reveal lands at once.
    expect(revealStepMs()).toBe(700);
  });
});

describe('BillPath logic', () => {
  test('marks the steps before, at and after the marker', () => {
    expect(pathSteps(STANDARD_PATH, 3).map((s) => s.state)).toEqual(['done', 'done', 'done', 'here', 'ahead', 'ahead', 'ahead']);
    expect(pathSteps(['Make', 'Enforce', 'Interpret'], 0)[0]?.state).toBe('here');
  });

  test('a marker past the end clamps to the last step', () => {
    expect(pathSteps(['A', 'B'], 9)[1]?.state).toBe('here');
  });
});

describe('BillPath skip', () => {
  test('a skipped step renders as skipped, wherever the marker is', () => {
    expect(pathSteps(STANDARD_PATH, 3, 1).map((s) => s.state)).toEqual(['done', 'skipped', 'done', 'here', 'ahead', 'ahead', 'ahead']);
  });
});
