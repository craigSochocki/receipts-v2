import { describe, expect, it } from 'vitest';
import { LINES, START, answer, finished, readNext, waiting } from './floor';

describe('read the floor', () => {
  it('stops at a motion until the reader guesses', () => {
    let s = START;
    for (let i = 0; i < 4; i++) s = readNext(s);
    expect(s.at).toBe(4);
    expect(waiting(s)).toBe(true);
    expect(readNext(s).at).toBe(4);
    expect(readNext(answer(s, 0)).at).toBe(5);
  });

  it('plays to the end once every pause is answered', () => {
    let s = START;
    while (!finished(s)) s = waiting(s) ? answer(s, 0) : readNext(s);
    expect(s.at).toBe(LINES.length);
    expect(Object.keys(s.answers)).toEqual(['4', '6', '10', '12', '13']);
  });
});
