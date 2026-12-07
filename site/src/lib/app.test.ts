import { describe, expect, it } from 'vitest';
import { filedThruText } from './app';

describe('filedThruText', () => {
  it('writes the date the receipt way', () => {
    expect(filedThruText('2026-11-30')).toBe('Filed thru 11/30/2026');
  });

  it('shows a dash when nothing is filed yet', () => {
    expect(filedThruText(null)).toBe('Filed thru —');
  });
});
