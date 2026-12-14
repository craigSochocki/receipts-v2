import { describe, expect, it } from 'vitest';
import { START, clotureYes, suspensionResult } from './level4';

describe('level 4 floor motions', () => {
  it('reaches cloture only with the change', () => {
    expect(clotureYes(START)).toBe(5);
    expect(clotureYes({ ...START, cloture: { changed: true, called: true } })).toBe(6);
  });

  it('passes both bills only with the popular one on the fast track', () => {
    const run = (a: 'fast' | 'slot', b: 'fast' | 'slot') => suspensionResult({ ...START, suspension: { a, b, run: true } });
    expect(run('slot', 'fast')).toMatch(/^Both pass/);
    expect(run('fast', 'fast')).toMatch(/short of the 6/);
    expect(run('slot', 'slot')).toBe('Only one slot. One bill sat in the pile.');
  });
});
