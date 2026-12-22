// Worked by hand from VERDICT.md; each expected score is arithmetic a reader can redo.

import { expect, test } from 'vitest';
import { blend, moneyWeight, verdict, votesScore, type IssueDials, type ScoredVote } from './verdict-score';

const MIDDLE: IssueDials = { health: 2, guns: 2, immigration: 2, economy: 2, democracy: 2 };

function final(match: boolean, issue: ScoredVote['issue'] = null): ScoredVote {
  return { procedural: false, weight: 1, match, issue };
}

function gate(match: boolean, weight = 0.5, issue: ScoredVote['issue'] = null): ScoredVote {
  return { procedural: true, weight, match, issue };
}

function times(count: number, vote: ScoredVote): ScoredVote[] {
  return Array.from({ length: count }, () => vote);
}

test('the worked example in VERDICT.md: votes 88, funding 60', () => {
  expect(blend(88, 60, moneyWeight('not_at_all'))).toBe(88);
  expect(blend(88, 60, moneyWeight('a_lot'))).toBe(78.2);
  expect(blend(88, 60, moneyWeight('decisive'))).toBe(72.6);
});

test('with only final votes outside the dials, the score is the plain match percent', () => {
  expect(votesScore([final(true), final(true), final(false)], MIDDLE))
    .toEqual({ score: 66.7, passage: 66.7, procedural: null, proceduralShare: 0 });
});

test('a bill in a cluster counts 1 plus its dial', () => {
  const votes = [final(true, 'health'), final(false)];
  expect(votesScore(votes, MIDDLE).score).toBe(75); // 3 of 4
  expect(votesScore(votes, { ...MIDDLE, health: 4 }).score).toBe(83.3); // 5 of 6
  expect(votesScore(votes, { ...MIDDLE, health: 0 }).score).toBe(50); // 1 of 2
});

test('below the cap, a procedural vote keeps its own weight', () => {
  // 4 finals at 1 and one gate at 0.5: the gate is 0.5 of 4.5.
  const score = votesScore([...times(4, final(true)), gate(false)], MIDDLE);
  expect(score.proceduralShare).toBeCloseTo(1 / 9);
  expect(score.score).toBe(88.9);
});

test('procedural votes never decide more than a quarter beside a final vote', () => {
  const score = votesScore([final(true), ...times(6, gate(false))], MIDDLE);
  expect(score).toEqual({ score: 75, passage: 100, procedural: 0, proceduralShare: 0.25 });
});

test('with no final vote, procedural votes are the whole votes score', () => {
  // 0.5 matched of 0.65.
  expect(votesScore([gate(true, 0.5), gate(false, 0.15)], MIDDLE))
    .toEqual({ score: 76.9, passage: null, procedural: 76.9, proceduralShare: 1 });
});

test('a missing factor drops out, and money set to not at all never decides alone', () => {
  expect(blend(70, null, 0.35)).toBe(70);
  expect(blend(null, 60, 0.35)).toBe(60);
  expect(blend(null, 60, 0)).toBeNull();
  expect(verdict([], null, 'a_lot', MIDDLE).stamp).toBeNull();
});

test('the stamps cut at over 85 and under 50 on the rounded score', () => {
  const stamp = (score: number) => verdict([], score, 'a_lot', MIDDLE).stamp;
  expect([85.1, 85, 50, 49.9].map(stamp)).toEqual(['EARNED IT', 'ON NOTICE', 'ON NOTICE', 'NOT FOR YOU']);
});

test('procedural votes that change the stamp say so', () => {
  const result = verdict([final(true), gate(false), gate(false)], null, 'a_lot', MIDDLE);
  expect(result).toMatchObject({ score: 75, stamp: 'ON NOTICE', moved: true, limited: false });
});

test('procedural votes alone move the stamp one level at most', () => {
  // Funding 90 alone earns it; one lost gate makes 90 x 35% = 31.5, two levels down, so it stops at notice.
  expect(verdict([gate(false)], 90, 'a_lot', MIDDLE))
    .toMatchObject({ score: 31.5, stamp: 'ON NOTICE', moved: true, limited: true });
});

test('a whole member by hand: two final votes, three gates, the cap, funding and the stamp', () => {
  // Health and guns at 2, so their bills count 3 times; the others count once.
  // Final votes: a match on a health bill (1 x 3 = 3) and a miss (1). 3 of 4 = 75.
  // Procedural: a match on cloture for a guns bill (0.5 x 3 = 1.5), a miss on a rule (0.25) and a match on a motion
  // to recommit (0.35). 1.85 of 2.1 = 88.095.
  // Share: 2.1 of 6.1 is 34%, over the cap, so 25%. Votes: 75 x 0.75 + 88.095 x 0.25 = 56.25 + 22.024 = 78.274.
  const votes = [final(true, 'health'), final(false), gate(true, 0.5, 'guns'), gate(false, 0.25), gate(true, 0.35)];
  expect(votesScore(votes, MIDDLE)).toEqual({ score: 78.3, passage: 75, procedural: 88.1, proceduralShare: 0.25 });
  // Funding 60 at A lot: 78.3 x 0.65 + 60 x 0.35 = 50.895 + 21 = 71.895.
  expect(verdict(votes, 60, 'a_lot', MIDDLE)).toMatchObject({ score: 71.9, stamp: 'ON NOTICE', moved: false });
});
