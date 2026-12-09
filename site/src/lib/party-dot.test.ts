import { describe, expect, test } from 'vitest';
import { partyDot } from './party-dot';

describe('partyDot', () => {
  test('reads FEC codes and the story file\'s words alike', () => {
    expect(partyDot('DEM')).toContain('pd-D');
    expect(partyDot('Republican')).toContain('>R<');
    expect(partyDot('IND')).toContain('aria-label="Independent"');
  });

  test('shows no dot for a party it does not know, or none filed', () => {
    expect(partyDot(null)).toBe('');
    expect(partyDot('LIB')).toBe('');
  });
});
