import { describe, expect, test } from 'vitest';
import { electionsOutline, floorGlossary, floorHouseLevels, floorLevelPages, floorPasses, floorSenateLevels, floorSharedFinalLevel, floorSharedLevels, floorTrackRows, moneyOutline, tracks } from './learn';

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
    for (const term of ['Previous question', 'Motion to table', 'Cloture', 'Procedural vote', 'Filibuster', 'Hold', 'Amendment', 'Continuing resolution', 'Markup', 'Point of order', 'Discharge petition']) {
      expect(terms).toContain(term);
    }
  });
});

describe('the level pages', () => {
  test('run 01 to 05, fork to 06h and 07h, and rejoin at 08, with the plan\u2019s final titles', () => {
    expect(floorLevelPages.map((p) => p.slug)).toEqual(['01', '02', '03', '04', '05', '06h', '07h', '08', '06s', '07s']);
    expect(floorLevelPages.map((p) => `${p.code} ${p.title}`)).toEqual([
      '01 Why rules exist', '02 Separate jobs', '03 Federal jobs and bills', '04 Two chambers',
      '05 Committees and the floor', '06H Reading the House floor', '07H Kill votes', '08 Workarounds',
      '06S Reading the Senate floor', '07S The filibuster',
    ]);
  });

  test('the next chain walks the whole track and ends at 08', () => {
    const bySlug = new Map(floorLevelPages.map((p) => [p.slug, p]));
    const chain: string[] = [];
    let at: string | undefined = '01';
    while (at !== undefined) {
      chain.push(at);
      at = bySlug.get(at)?.next;
    }
    expect(chain).toEqual(['01', '02', '03', '04', '05', '06h', '07h', '08']);
  });

  test('levels with a verified record carry its source; the guess levels are 04, 06h and 07h', () => {
    for (const p of floorLevelPages) {
      if (p.record !== undefined) expect(p.record.sourceUrl.length).toBeGreaterThan(0);
    }
    expect(floorLevelPages.filter((p) => p.guess !== undefined).map((p) => p.slug)).toEqual(['04', '06h', '07h', '06s', '07s']);
    expect(floorLevelPages.filter((p) => p.record !== undefined && p.placeholder !== true).map((p) => p.slug)).toEqual(['04', '06h', '07h']);
  });
});

describe('the layered passes', () => {
  test('Pass 1 is the simple road, Pass 2 is both chambers shaping, Pass 3 is workarounds', () => {
    const bySlug = new Map(floorLevelPages.map((p) => [p.slug, p.pass]));
    expect(['01', '02', '03', '04'].map((s) => bySlug.get(s))).toEqual([1, 1, 1, 1]);
    expect(['05', '06h', '07h', '06s', '07s'].map((s) => bySlug.get(s))).toEqual([2, 2, 2, 2, 2]);
    expect(bySlug.get('08')).toBe(3);
    expect(floorPasses.map((p) => p.name)).toEqual([
      'The simple road',
      'How each chamber shapes a bill',
      'Rules, pressure, and workarounds',
    ]);
  });

  test('the track rows carry the same passes as the level pages', () => {
    const byId = new Map(floorLevelPages.map((p) => [`floor/${p.slug}`, p.pass]));
    for (const row of floorTrackRows) expect(row.pass).toBe(byId.get(row.id));
  });
});

describe('the Senate pages (chunk 9)', () => {
  test('exist as PLACEHOLDER drafts on the real record, chained to 08', () => {
    const s06 = floorLevelPages.find((p) => p.slug === '06s');
    const s07 = floorLevelPages.find((p) => p.slug === '07s');
    expect(s06).toMatchObject({ code: '06S', title: 'Reading the Senate floor', placeholder: true, next: '07s' });
    expect(s07).toMatchObject({ code: '07S', title: 'The filibuster', placeholder: true, next: '08' });
    expect(s06?.visual).toMatchObject({ kind: 'dots', source: 'senate-passage' });
    expect(s07?.visual).toMatchObject({ kind: 'dots', source: 'cloture-hr5371', threshold: 'sixty' });
  });
});

describe('level visuals (section 10a)', () => {
  test('every written level carries a visual from the shared kit', () => {
    for (const p of floorLevelPages) expect(p.visual, p.slug).toBeDefined();
    expect(floorLevelPages.find((p) => p.slug === '04')?.visual?.kind).toBe('dots-pair');
    expect(floorLevelPages.find((p) => p.slug === '06h')?.visual?.kind).toBe('dots-sequence');
    expect(floorLevelPages.find((p) => p.slug === '07h')?.visual?.kind).toBe('dots');
    expect(floorLevelPages.find((p) => p.slug === '08')?.visual).toMatchObject({ kind: 'bill-path', skip: 1 });
  });
});
