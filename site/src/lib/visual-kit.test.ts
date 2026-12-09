import { describe, expect, test } from 'vitest';
import { pathSteps, STANDARD_PATH } from './bill-path';
import { dotClass, placeDots, revealStepMs, sortedVotes, tallyOf, tallyText, thresholdCount, thresholdLabel, thresholdX, type MemberVote } from './chamber-dots';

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
    expect(thresholdX('majority', tally, 5)).toBe(120);
    expect(thresholdX(null, tally, 5)).toBeNull();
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
