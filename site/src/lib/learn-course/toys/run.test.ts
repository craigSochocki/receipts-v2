import { describe, expect, it } from 'vitest';
import { START, outcomeLine } from './run';

describe('run for the seat', () => {
  it('wins a safe seat by playing to the base, and loses its primary by playing to the middle', () => {
    expect(outcomeLine({ ...START, district: 'safe', strategy: 'base' })).toBe('You win both: the primary 6 to 3, and the general 6 to 3.');
    expect(outcomeLine({ ...START, district: 'safe', strategy: 'mid' })).toBe('You lose the primary, 3 to 6. You would have won the general.');
  });

  it('loses a swing general by playing to the base', () => {
    expect(outcomeLine({ ...START, district: 'swing', strategy: 'base' })).toBe('You win the primary, 6 to 3, then lose the general, 4 to 5.');
  });

  it('says nothing until both choices are made', () => {
    expect(outcomeLine({ ...START, district: 'safe' })).toBe('');
  });
});
