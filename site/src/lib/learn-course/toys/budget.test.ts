import { describe, expect, it } from 'vitest';
import { START, adjust, left, yesCount } from './budget';

const give = (blocks: number[]) => blocks.reduce((s, n, area) => Array.from({ length: n }).reduce<typeof START>((t) => adjust(t, area, 1), s), START);

describe('pass a budget', () => {
  it('passes when enough areas get what their members want', () => {
    expect(yesCount(give([0, 3, 3, 2]))).toBe(6);
  });

  it('cannot spend more than the pot', () => {
    const s = give([4, 3, 2, 0]);
    expect(left(s)).toBe(0);
    expect(adjust(s, 3, 1)).toBe(s);
  });

  it('never goes below zero', () => {
    expect(adjust(START, 0, -1).blocks[0]).toBe(0);
  });
});
