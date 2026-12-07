import { describe, expect, test } from 'vitest';
import { figuresChangedSince, loadScreen, pinnedSnapshot, shareUrl } from './data';
import type { Figure } from './screens.generated';

const fig = (key: string, value: number | null): Figure => ({ key, label: key.toUpperCase(), value });

describe('figuresChangedSince', () => {
  test('one cent is a change and is named', () => {
    expect(figuresChangedSince([fig('a', 100)], [fig('a', 101)])).toEqual([{ key: 'a', label: 'A', was: 100, now: 101 }]);
  });
  test('same figures in another order are no change', () => {
    expect(figuresChangedSince([fig('a', 1), fig('b', 2)], [fig('b', 2), fig('a', 1)])).toEqual([]);
  });
  test('a figure that disappears is a change', () => {
    expect(figuresChangedSince([fig('a', 1)], [])).toEqual([{ key: 'a', label: 'A', was: 1, now: null }]);
  });
  test('a new figure is a change, after the pinned ones', () => {
    expect(figuresChangedSince([fig('a', 1)], [fig('b', 2), fig('a', 3)]).map((c) => c.key)).toEqual(['a', 'b']);
  });
  test('null to a value is a change', () => {
    expect(figuresChangedSince([fig('a', null)], [fig('a', 5)])).toHaveLength(1);
  });
});

describe('snapshots', () => {
  test('a good snapshot param is kept', () => {
    expect(pinnedSnapshot(new URL('https://x/?snapshot=2026-12-07.2'))).toBe('2026-12-07.2');
  });
  test('a bad snapshot param is ignored', () => {
    expect(pinnedSnapshot(new URL('https://x/?snapshot=../latest'))).toBeNull();
  });
  test('a share link pins the snapshot and keeps the member', () => {
    expect(shareUrl('/receipts/member?id=H6XX01001', '2026-12-07')).toBe('/receipts/member?id=H6XX01001&snapshot=2026-12-07');
  });
});

describe('loadScreen', () => {
  const served: Record<string, unknown> = {
    '/data/latest': { snapshot: '2026-12-08' },
    '/data/2026-12-08/story.json': { schema: 'story/1' },
    '/data/2026-12-07/story.json': { schema: 'story/1', old: true },
  };
  const fetcher = (async (input: string | URL | Request) => {
    const body = served[String(input)];
    return body === undefined ? new Response('', { status: 404 }) : Response.json(body);
  }) as typeof fetch;

  test('with no snapshot it reads latest first', async () => {
    expect(await loadScreen('story.json', undefined, fetcher)).toEqual({ snapshot: '2026-12-08', screen: { schema: 'story/1' } });
  });
  test('a pinned snapshot is read as is', async () => {
    expect((await loadScreen('story.json', '2026-12-07', fetcher)).screen).toEqual({ schema: 'story/1', old: true });
  });
  test('a missing file says which', async () => {
    await expect(loadScreen('members/H6XX09009.json', '2026-12-07', fetcher)).rejects.toThrow('members/H6XX09009.json');
  });
});
