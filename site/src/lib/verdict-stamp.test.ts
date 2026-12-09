import { describe, expect, test } from 'vitest';
import { renderStamp, verdictOf } from './verdict-stamp';

describe('verdictOf', () => {
  test('over 85 earns it, and 85 itself does not', () => {
    expect(verdictOf(86)).toBe('earned');
    expect(verdictOf(100)).toBe('earned');
    expect(verdictOf(85)).toBe('notice');
  });
  test('under 50 is not for you, and 50 itself is on notice', () => {
    expect(verdictOf(49)).toBe('not_for_you');
    expect(verdictOf(0)).toBe('not_for_you');
    expect(verdictOf(50)).toBe('notice');
  });
  test('no score when there is no percent', () => {
    expect(verdictOf(null)).toBe('none');
  });
});

describe('renderStamp', () => {
  test('shows the stamp, the percent and the bill count', () => {
    const html = renderStamp(92, 1);
    expect(html.includes('EARNED')).toBe(true);
    expect(html.includes('Matches you: 92%')).toBe(true);
    expect(html.includes('on 1 bill you rated')).toBe(true);
  });
  test('says why there is no score', () => {
    expect(renderStamp(null, 0).includes('no match score')).toBe(true);
  });
});
