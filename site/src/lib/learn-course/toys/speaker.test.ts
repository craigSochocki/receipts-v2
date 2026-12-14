import { describe, expect, it } from 'vitest';
import { START, runWeek, toggle, upset } from './speaker';

const pick = (...ids: string[]) => ids.reduce(toggle, START);

describe('be the Speaker', () => {
  it('upsets everyone with no slots used', () => {
    expect(upset(START)).toBe(9);
  });

  it('keeps the job when the slots please enough of the party', () => {
    expect(runWeek(pick('mine', 'farm', 'tax')).kept).toBe(true);
    expect(runWeek(pick('mine', 'post', 'bord')).kept).toBe(false);
  });

  it('allows only three slots, and none after the week is won', () => {
    expect(pick('mine', 'farm', 'tax', 'hwy').picked).toEqual(['mine', 'farm', 'tax']);
    expect(toggle(runWeek(pick('mine', 'farm', 'tax')), 'mine').picked).toHaveLength(3);
  });

  it('does not run the week short of three bills', () => {
    expect(runWeek(pick('mine')).kept).toBeNull();
  });
});
