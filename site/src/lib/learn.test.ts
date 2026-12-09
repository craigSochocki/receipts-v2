import { describe, expect, test } from 'vitest';
import { electionsOutline, floorGlossary, floorHouseLevels, floorSenateLevels, floorSharedFinalLevel, floorSharedLevels, moneyOutline, tracks } from './learn';

describe('learn tracks', () => {
  test('the tracks are in the decided order: floor, elections, money', () => {
    expect(tracks.map((track) => track.slug)).toEqual(['floor', 'elections', 'money']);
  });

  test('the floor track is built and the other two are labeled outlines', () => {
    expect(tracks.map((track) => track.status)).toEqual(['built', 'outline', 'outline']);
  });
});

describe('the floor ladder', () => {
  test('the shared levels run 1 to 5, both chamber paths carry 6 and 7, and level 8 rejoins', () => {
    expect(floorSharedLevels.map((level) => level.n)).toEqual([1, 2, 3, 4, 5]);
    expect(floorHouseLevels.map((level) => level.n)).toEqual([6, 7]);
    expect(floorSenateLevels.map((level) => level.n)).toEqual([6, 7]);
    expect(floorSharedFinalLevel.n).toBe(8);
  });

  test('every built level carries its idea and its text', () => {
    for (const level of [...floorSharedLevels, ...floorHouseLevels, ...floorSenateLevels, floorSharedFinalLevel]) {
      expect(level.idea.length).toBeGreaterThan(0);
      expect(level.body).toBeTruthy();
    }
  });

  test('both outline tracks carry all eight level ideas', () => {
    expect(electionsOutline.map((level) => level.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
    expect(moneyOutline.map((level) => level.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
  });

  test('try-its sit only where a check tests the idea: 4, house 6 and 7, senate 6', () => {
    const sharedAndHouse = [...floorSharedLevels, ...floorHouseLevels, floorSharedFinalLevel]
      .filter((level) => level.tryIt !== undefined)
      .map((level) => level.n);
    expect(sharedAndHouse).toEqual([4, 6, 7]);
    const senate = floorSenateLevels.filter((level) => level.tryIt !== undefined).map((level) => level.n);
    expect(senate).toEqual([6]);
  });

  test('every try-it points at a real source and its answer is one of its options', () => {
    for (const level of [...floorSharedLevels, ...floorHouseLevels, ...floorSenateLevels]) {
      if (level.tryIt === undefined) continue;
      expect(level.tryIt.sourceUrl.length).toBeGreaterThan(0);
      expect(level.tryIt.answer).toBeGreaterThanOrEqual(0);
      expect(level.tryIt.answer).toBeLessThan(level.tryIt.options.length);
    }
  });

  test('the glossary explains the procedural votes the ladder names', () => {
    const terms = floorGlossary.map((entry) => entry.term);
    for (const term of ['Previous question', 'Motion to table', 'Cloture', 'Procedural vote']) {
      expect(terms).toContain(term);
    }
  });
});
