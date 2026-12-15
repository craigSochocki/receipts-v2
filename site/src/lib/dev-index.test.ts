import { describe, expect, it } from 'vitest';
import { devLinkFrom, groupByArea, learnToyLinks, routeFor } from './dev-index';
import { HOLD_MS, onLongPress } from './long-press';

describe('dev index', () => {
  it('maps a page file to its route', () => {
    expect(routeFor('../pages/receipts/review.astro')).toBe('/receipts/review');
    expect(routeFor('../pages/index.astro')).toBe('/');
    expect(routeFor('./receipts/votes.astro')).toBe('/receipts/votes');
    expect(routeFor('../pages/receipts/app/index.astro')).toBe('/receipts/app');
  });

  it('reads the @dev marker and skips pages without one', () => {
    const source = '---\n// @dev Review | Review queue | Matches waiting for a call.\nimport x from "y";\n---';
    expect(devLinkFrom('../pages/receipts/review.astro', source)).toEqual({
      area: 'Review', href: '/receipts/review', label: 'Review queue', note: 'Matches waiting for a call.',
    });
    expect(devLinkFrom('../pages/learn.astro', '---\n// A public page.\n---')).toBeNull();
  });

  it('links the first step of each toy once', () => {
    const links = learnToyLinks([
      { n: 1, h: 'Intro' },
      { n: 2, h: 'Push a bill', toy: 'bill' },
      { n: 3, h: 'Check', toy: 'bill' },
      { n: 4, h: 'Be the Speaker', toy: 'speaker' },
    ]);
    expect(links.map((link) => link.href)).toEqual(['/learn#step-2', '/learn#step-4']);
  });

  it('groups links by area in first-seen order', () => {
    const a = { area: 'Review', href: '/a', label: 'A', note: '' };
    const b = { area: 'Learn', href: '/b', label: 'B', note: '' };
    const c = { area: 'Review', href: '/c', label: 'C', note: '' };
    expect(groupByArea([a, b, c])).toEqual([['Review', [a, c]], ['Learn', [b]]]);
  });
});

// A stand-in element and clock, so the press can be driven without a browser.
function harness() {
  const handlers: Record<string, ((event: any) => void)[]> = {};
  const element = {
    addEventListener: (type: string, run: (event: any) => void) => (handlers[type] ??= []).push(run),
  } as unknown as HTMLElement;
  let pending: { run: () => void; at: number } | null = null;
  let now = 0;
  const timers = {
    set: (run: () => void, ms: number) => ((pending = { run, at: now + ms }), 1),
    clear: () => (pending = null),
  };
  const send = (type: string, event: Record<string, unknown> = {}) => {
    const full = { clientX: 0, clientY: 0, defaultPrevented: false, preventDefault() { full.defaultPrevented = true; }, ...event };
    handlers[type]?.forEach((run) => run(full));
    return full;
  };
  const wait = (ms: number) => {
    now += ms;
    if (pending && pending.at <= now) { const { run } = pending; pending = null; run(); }
  };
  let fired = 0;
  onLongPress(element, () => fired++, timers);
  return { send, wait, fired: () => fired };
}

describe('long press', () => {
  it('fires after the hold and swallows the click that follows', () => {
    const h = harness();
    h.send('pointerdown');
    h.wait(HOLD_MS);
    h.send('pointerup');
    expect(h.fired()).toBe(1);
    expect(h.send('click').defaultPrevented).toBe(true);
  });

  it('leaves a normal tap alone', () => {
    const h = harness();
    h.send('pointerdown');
    h.wait(200);
    h.send('pointerup');
    h.wait(HOLD_MS);
    expect(h.fired()).toBe(0);
    expect(h.send('click').defaultPrevented).toBe(false);
  });

  it('cancels when the finger moves, as in a scroll', () => {
    const h = harness();
    h.send('pointerdown', { clientX: 0, clientY: 0 });
    h.send('pointermove', { clientX: 0, clientY: 30 });
    h.wait(HOLD_MS);
    expect(h.fired()).toBe(0);
  });
});
