import { describe, expect, test } from 'vitest';
import { entryById } from './term-matcher';
import { createMarker, sheetHtml } from './learn-terms';

describe('the Learn term marker', () => {
  test('marks the first use of a term across a page and leaves later uses plain', () => {
    const marker = createMarker();
    const first = marker.mark('Cloture failed.');
    expect(first.filter((s) => s.entry !== undefined).map((s) => s.entry?.id)).toEqual(['cloture']);
    const second = marker.mark('A later cloture vote also failed.');
    expect(second.every((s) => s.entry === undefined)).toBe(true);
    expect(second.map((s) => s.text).join('')).toBe('A later cloture vote also failed.');
  });

  test('marks each term once, in reading order across nodes', () => {
    const marker = createMarker();
    marker.mark('The bill passed.');
    const segments = marker.mark('Another bill, then the motion to recommit.');
    expect(segments.filter((s) => s.entry !== undefined).map((s) => s.entry?.id)).toEqual(['motion-to-recommit']);
  });
});

describe('the term sheet', () => {
  test('shows the plain meaning, a Go deeper link when a level is set, and the glossary anchor', () => {
    const recommit = entryById('motion-to-recommit');
    expect(recommit).not.toBeNull();
    const html = sheetHtml(recommit as NonNullable<typeof recommit>);
    expect(html).toContain('send a bill back to its committee');
    expect(html).toContain('href="/receipts/app/learn/floor/07h"');
    expect(html).toContain('href="/receipts/app/learn/glossary#term-motion-to-recommit"');
  });

  test('a term with no level gets no Go deeper link', () => {
    const cloture = entryById('cloture');
    expect(cloture).not.toBeNull();
    expect(sheetHtml(cloture as NonNullable<typeof cloture>)).not.toContain('Go deeper');
  });
});

describe('the rollout seeding', () => {
  test('a marker seeded with pre-used terms does not mark them again', () => {
    const marker = createMarker(['cloture']);
    const segments = marker.mark('Cloture failed; the bill died.');
    expect(segments.filter((s) => s.entry !== undefined).map((s) => s.entry?.id)).toEqual(['bill']);
  });
});
