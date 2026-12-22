import { describe, expect, test } from 'vitest';
import { EARNED_OVER, NOT_FOR_YOU_UNDER, renderStamp, verdictOf } from './verdict-stamp';
import spec from './verdict-spec.generated.json';

test('every stamp in the spec has a face, and the cut-offs are Craig\'s', () => {
  expect(spec.stamps.map((stamp) => verdictOf(stamp.label))).toEqual(['earned', 'notice', 'not_for_you']);
  expect(verdictOf(null)).toBe('none');
  expect([EARNED_OVER, NOT_FOR_YOU_UNDER]).toEqual([85, 50]);
});

describe('renderStamp', () => {
  test('shows the stamp and the score', () => {
    const html = renderStamp(92.5, 'EARNED IT');
    expect(html).toContain('aria-label="Earned it"');
    expect(html).toContain('Verdict score: 92.5 of 100');
  });
  test('says why there is no score', () => {
    expect(renderStamp(null, null)).toContain('there is no score yet');
  });
});
