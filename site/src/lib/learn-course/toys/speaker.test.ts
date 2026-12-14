import { describe, expect, it } from 'vitest';
import { START, retryWeek, runWeek, toggle, upset } from './speaker';

const schedule = (...ids: string[]) => ids.reduce(toggle, START);

describe('be the speaker', () => {
  it('waits for all 3 slots before running the week', () => {
    expect(runWeek(schedule('mine', 'tax')).kept).toBeNull();
  });

  it('keeps the job when the party bills get the slots', () => {
    const week = runWeek(schedule('tax', 'farm', 'bord'));
    expect(upset(week)).toBe(2);
    expect(week.kept).toBe(true);
  });

  it('loses the job when your own bill takes a party slot', () => {
    const week = runWeek(schedule('mine', 'post', 'hwy'));
    expect(upset(week)).toBe(6);
    expect(week.kept).toBe(false);
  });

  it('ignores a fourth bill and lets a slot be taken back', () => {
    expect(toggle(schedule('mine', 'tax', 'farm'), 'hwy').scheduled).toEqual(['mine', 'tax', 'farm']);
    expect(toggle(schedule('mine', 'tax'), 'mine').scheduled).toEqual(['tax']);
  });

  it('clears the week on retry', () => {
    expect(retryWeek(runWeek(schedule('mine', 'post', 'hwy')))).toEqual(START);
  });
});
