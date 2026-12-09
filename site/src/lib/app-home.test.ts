import { describe, expect, test } from 'vitest';
import { doorTwoText, totalRaised } from './app-home';

describe('totalRaised', () => {
  test('adds the House and Senate individual and committee gifts, and leaves bloc figures out', () => {
    expect(totalRaised([
      { key: 'house:individual_cents', label: 'a', value: 100 },
      { key: 'house:committee_cents', label: 'b', value: 20 },
      { key: 'senate:individual_cents', label: 'c', value: 3 },
      { key: 'bloc:aipac', label: 'd', value: 999 },
    ])).toBe(123);
  });
  test('is null, never zero, when nothing is filed', () => {
    expect(totalRaised([{ key: 'house:individual_cents', label: 'a', value: null }])).toBe(null);
    expect(totalRaised([])).toBe(null);
  });
});

describe('doorTwoText', () => {
  test('invites a first visit to rate five bills', () => {
    expect(doorTwoText(null)).toBe('Rate 5 real bills, then see how your member voted.');
  });
  test('welcomes a returning visitor back with their count', () => {
    expect(doorTwoText(JSON.stringify({ a: 'support', b: 'skip' })).startsWith('You have rated 2 bills.')).toBe(true);
    expect(doorTwoText(JSON.stringify({ a: 'oppose' })).startsWith('You have rated 1 bill.')).toBe(true);
  });
});
