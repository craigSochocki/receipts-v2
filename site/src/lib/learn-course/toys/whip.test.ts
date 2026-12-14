import { describe, expect, it } from 'vitest';
import { START, applyPressure, holdVote, offerFavor, yesCount } from './whip';

const select = (i: number) => (s: typeof START) => ({ ...s, selected: i });

describe('whip the votes', () => {
  it('starts two short, with four sure', () => {
    expect(yesCount(START)).toBe(4);
    expect(holdVote(START).passed).toBe(false);
  });

  it('wins with a favor where it is wanted and pressure where it bends', () => {
    let s = offerFavor(select(5)(START));
    s = applyPressure(select(6)(s));
    expect(yesCount(s)).toBe(6);
    expect(holdVote(s).passed).toBe(true);
  });

  it('angers a member who will not be pushed, and spends favors even when they fail', () => {
    const pushed = applyPressure(select(5)(START));
    expect(pushed.angry).toBe(1);
    const wasted = offerFavor(select(6)(START));
    expect(wasted.favors).toBe(1);
    expect(yesCount(wasted)).toBe(4);
  });

  it('moves no one who will never move', () => {
    expect(yesCount(applyPressure(offerFavor(select(7)(START))))).toBe(4);
  });
});
