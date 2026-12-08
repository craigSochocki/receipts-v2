import { describe, expect, test } from 'vitest';
import { individualShare, isPeopleFunded, peopleFundedLine } from './people-funded';
import type { ExploreSeat } from './screens.generated';

// Placeholder seats, not real filings.
function seat(itemized: number | null, small: number | null, committee: number | null, earmarks: number | null = null): ExploreSeat {
  return {
    chamber: 'H', seat: 'XX-01', party: 'Democrat', caucus: null, name: 'Placeholder', candidate_id: 'H6XX01001',
    individual_itemized_cents: itemized, individual_unitemized_cents: small, aipac_earmark_cents: earmarks,
    committee_contributions_cents: committee, blocs: [], current_mark: null, career_mark: null,
  };
}

describe('People-funded', () => {
  test('counts small gifts as individual money', () => {
    expect(individualShare(seat(600, 300, 100))).toBe(0.9);
    expect(isPeopleFunded(seat(600, 300, 100))).toBe(true);
    expect(isPeopleFunded(seat(600, null, 100))).toBe(false);
  });

  test('counts AIPAC earmarks as bloc money, not individual gifts', () => {
    expect(individualShare(seat(1000, 0, 0, 200))).toBe(0.8);
    expect(isPeopleFunded(seat(1000, 0, 0, 200))).toBe(false);
  });

  test('a seat with no money filed is not called out', () => {
    expect(individualShare(seat(null, null, null))).toBeNull();
    expect(isPeopleFunded(null)).toBe(false);
    expect(peopleFundedLine(seat(null, null, null))).toBe('');
  });

  test('the member line stamps the seat and rounds its share down', () => {
    const line = peopleFundedLine(seat(9950, 0, 50));
    expect(line).toContain('<p class="stamp people">People-funded</p>');
    expect(line).toContain('99% of this cycle');
  });
});
