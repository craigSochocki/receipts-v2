import { describe, expect, it } from 'vitest';
import { foundLine, isZip, lookUp, roughState } from './rep';

describe('find your rep (placeholder lookup)', () => {
  it('reads a state from the first three digits', () => {
    expect(roughState('10001')).toBe('NY');
    expect(roughState('20500')).toBe('DC');
    expect(roughState('94110')).toBe('CA');
    expect(roughState('00900')).toBeNull();
  });

  it('accepts only five digits', () => {
    expect(isZip(' 60614 ')).toBe(true);
    expect(isZip('6061')).toBe(false);
  });

  it('says DC has no senators', () => {
    expect(foundLine(lookUp('20001'))).toBe('Found your rep. DC has no senators. Keep scrolling.');
  });
});
