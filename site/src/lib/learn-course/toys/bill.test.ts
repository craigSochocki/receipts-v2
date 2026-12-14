import { describe, expect, it } from 'vitest';
import { START, ask, callVote, pick, reasonOf, replay, toggleChange, yesCount } from './bill';

describe('push a bill', () => {
  it('fails the committee as written and passes it with the change', () => {
    expect(callVote(START, 'c').result.c).toBe('failed');
    expect(callVote(toggleChange(START, 'c'), 'c').result.c).toBe('passed');
  });

  it('needs the change to win the room of 9', () => {
    expect(yesCount(START, 'r')).toBe(4);
    expect(yesCount(toggleChange(START, 'r'), 'r')).toBe(6);
  });

  it('starts the asking over when the bill changes', () => {
    const asked = ask(START, 'r', 2);
    expect(toggleChange(asked, 'r').asked.r).toEqual([]);
  });

  it('has a member say when the change moved them', () => {
    expect(reasonOf(toggleChange(START, 'c'), 'c', 1)).toBe('The change won me over.');
    expect(reasonOf(toggleChange(START, 'r'), 'r', 2)).toMatch(/^The change lost me\./);
  });

  it('keeps the idea when replaying from the committee', () => {
    const played = callVote(toggleChange(pick(START, 'lib'), 'c'), 'c');
    expect(replay({ ...played, guess: 0 })).toEqual({ ...START, id: 'lib', name: 'Library cards for every kid' });
  });
});
