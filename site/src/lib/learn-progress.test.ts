import { describe, expect, test } from 'vitest';
import { LEARN_PROGRESS_KEY, markDone, nextUnread, parseProgress, progressLine, readProgress, recordDone } from './learn-progress';

function fakeStorage(): { getItem: (k: string) => string | null; setItem: (k: string, v: string) => void; box: Map<string, string> } {
  const box = new Map<string, string>();
  return { box, getItem: (k) => box.get(k) ?? null, setItem: (k, v) => void box.set(k, v) };
}

describe('Learn progress ticks', () => {
  test('parses the stored shape and shrugs off anything else', () => {
    expect(parseProgress('{"done":["floor/01"],"updated":"2026-12-09"}')).toEqual({ done: ['floor/01'], updated: '2026-12-09' });
    expect(parseProgress(null)).toEqual({ done: [], updated: '' });
    expect(parseProgress('not json')).toEqual({ done: [], updated: '' });
    expect(parseProgress('{"done":"floor/01"}')).toEqual({ done: [], updated: '' });
    expect(parseProgress('{"done":["floor/01","floor/01"]}').done).toEqual(['floor/01']);
  });

  test('markDone adds a tick once and stamps the time', () => {
    const now = new Date('2026-12-09T12:00:00Z');
    const once = markDone({ done: [], updated: '' }, 'floor/07h', now);
    expect(once).toEqual({ done: ['floor/07h'], updated: '2026-12-09T12:00:00.000Z' });
    expect(markDone(once, 'floor/07h', now)).toBe(once);
  });

  test('recordDone round-trips through storage under the plan key', () => {
    const storage = fakeStorage();
    recordDone('floor/01', storage);
    expect(storage.box.has(LEARN_PROGRESS_KEY)).toBe(true);
    expect(readProgress(storage).done).toEqual(['floor/01']);
  });

  test('no storage, no ticks, no crash', () => {
    expect(readProgress(null)).toEqual({ done: [], updated: '' });
    expect(recordDone('floor/01', null).done).toEqual(['floor/01']);
  });
});

describe('track list helpers', () => {
  const order = ['floor/01', 'floor/02', 'floor/03', 'floor/04', 'floor/05', 'floor/06h', 'floor/07h', 'floor/08'];
  test('nextUnread finds the first unticked level', () => {
    expect(nextUnread([], order)).toBe('floor/01');
    expect(nextUnread(['floor/01', 'floor/02'], order)).toBe('floor/03');
    expect(nextUnread(order, order)).toBeNull();
  });
  test('progressLine counts only this track\u2019s ticks and stays silent at zero', () => {
    expect(progressLine([], order)).toBeNull();
    expect(progressLine(['floor/01', 'floor/07h', 'money/01'], order)).toBe('2 of 8');
  });
});
