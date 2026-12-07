import { describe, expect, test } from 'vitest';
import { countLine, matches, noFilters, renderChips } from './explore';
import type { ExploreSeat, SeatLine } from './screens.generated';
import type { Dot } from './story';

// Placeholder seats, not real filings.
function dot(chamber: 'H' | 'S', party: string | null, blocs: string[], mark: string | null): Dot {
  const seat: SeatLine = {
    seat: 'XX-01', party, caucus: null, name: party ? 'Placeholder' : null, candidate_id: null, basis: 'called',
    money_matched: false, current_mark: mark, current_years: null, career_mark: null,
  };
  const money: ExploreSeat = {
    chamber, seat: 'XX-01', party, caucus: null, name: null, candidate_id: null,
    individual_itemized_cents: party ? 100 : null, committee_contributions_cents: null,
    blocs: blocs.map((bloc) => ({ bloc, rule: 'placeholder', amount_cents: 1, contribution_count: 1 })),
    current_mark: mark, career_mark: null,
  };
  return { chamber, seat, money };
}

const dots = [
  dot('H', 'Democrat', ['aipac'], 'not_clean'),
  dot('H', 'Republican', ['corporate_pac'], 'not_clean'),
  dot('S', 'Independent', [], 'clean'),
  dot('H', null, [], null),
];

describe('matches', () => {
  test('chips in one row widen the match and rows narrow it', () => {
    const filters = noFilters();
    filters.party.add('Democrat').add('Republican');
    expect(dots.map((item) => matches(item, filters))).toEqual([true, true, false, false]);
    filters.group.add('corporate');
    expect(dots.map((item) => matches(item, filters))).toEqual([false, true, false, false]);
  });

  test('Independent covers every party but the two big ones, and an open seat matches no party chip', () => {
    const filters = noFilters();
    filters.party.add('other');
    expect(dots.map((item) => matches(item, filters))).toEqual([false, false, true, false]);
  });

  test('the Clean chips read the current term mark', () => {
    const filters = noFilters();
    filters.clean.add('clean');
    expect(dots.map((item) => matches(item, filters))).toEqual([false, false, true, false]);
  });
});

describe('countLine and chips', () => {
  test('counts the matches, and says so when nothing matches', () => {
    const filters = noFilters();
    expect(countLine(dots, filters)).toBe('4 seats. Pick chips to light up the seats that match.');
    filters.chamber.add('S');
    expect(countLine(dots, filters)).toBe('1 of 4 seats match.');
    filters.group.add('aipac');
    expect(countLine(dots, filters)).toBe('No seats match these chips.');
  });

  test('a picked chip is pressed', () => {
    const filters = noFilters();
    filters.chamber.add('H');
    expect(renderChips(filters)).toContain('data-row="chamber" data-value="H" aria-pressed="true"');
    expect(renderChips(filters)).toContain('data-row="chamber" data-value="S" aria-pressed="false"');
  });
});
