import { describe, expect, test } from 'vitest';
import { entryById, findFirstUses, glossaryEntries, markFirstUses, patternFor } from './term-matcher';

describe('the glossary data file', () => {
  test('every entry carries the plan fields, and ids are unique', () => {
    expect(glossaryEntries.length).toBeGreaterThanOrEqual(19);
    const ids = new Set<string>();
    for (const entry of glossaryEntries) {
      expect(entry.term.length).toBeGreaterThan(0);
      expect(entry.aliases.length).toBeGreaterThan(0);
      expect(entry.plain.length).toBeGreaterThan(10);
      expect(ids.has(entry.id)).toBe(false);
      ids.add(entry.id);
    }
  });

  test('floor terms carry their level or chamber, per the plan', () => {
    expect(entryById('motion-to-recommit')?.level).toBe('floor/07h');
    expect(entryById('cloture')?.chamber).toBe('senate');
    expect(entryById('previous-question')?.level).toBe('floor/07h');
  });
});

describe('the term matcher', () => {
  test('finds the first use only, case-insensitive, whole words', () => {
    const matches = findFirstUses('The rule passed. Later, the RULE was forgotten, and cloture failed. Another cloture vote followed.');
    expect(matches.map((m) => m.entry.id)).toEqual(['rule-for-a-bill', 'cloture']);
    expect(matches[0]?.shown).toBe('The rule');
  });

  test('never matches PAC inside AIPAC, and matches the plural', () => {
    expect(findFirstUses("AIPAC's own filing").map((m) => m.entry.id)).toEqual([]);
    expect(findFirstUses('corporate PACs gave').map((m) => m.entry.id)).toEqual(['pac']);
  });

  test('a longer alias wins over a shorter overlapping one', () => {
    const matches = findFirstUses('The motion to table ended it.');
    expect(matches.map((m) => m.entry.id)).toEqual(['motion-to-table']);
  });

  test('markFirstUses splits the text at the marked uses', () => {
    const segments = markFirstUses('Cloture failed, so no vote on the bill.');
    expect(segments.map((s) => s.text).join('')).toBe('Cloture failed, so no vote on the bill.');
    expect(segments.filter((s) => s.entry !== undefined).map((s) => s.entry?.id)).toEqual(['cloture', 'bill']);
  });

  test('patternFor anchors on word boundaries', () => {
    const pac = entryById('pac');
    expect(pac).not.toBeNull();
    expect(patternFor(pac as NonNullable<typeof pac>).test('xPACx')).toBe(false);
  });
});
