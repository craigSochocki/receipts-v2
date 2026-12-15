import { describe, expect, test } from 'vitest';
import {
  blocCents, cleanShade, countLine, keyLine, matches, memberRows, noFilters, renderChips, renderColorBy, shadeFor,
} from './explore';
import type { ExploreSeat, SeatLine } from './screens.generated';
import type { Dot } from './story';

// Placeholder seats, not real filings.
function dot(
  chamber: 'H' | 'S', party: string | null, blocs: string[], mark: string | null, career: string | null = null,
): Dot {
  const seat: SeatLine = {
    seat: 'XX-01', party, caucus: null, name: party ? 'Placeholder' : null, candidate_id: null, basis: 'called',
    money_matched: false, current_mark: mark, current_years: null, career_mark: null,
  };
  const money: ExploreSeat = {
    chamber, seat: 'XX-01', party, caucus: null, name: null, candidate_id: null,
    individual_itemized_cents: party ? 100 : null, individual_unitemized_cents: null, aipac_earmark_cents: null, committee_contributions_cents: null,
    blocs: blocs.map((bloc) => ({ bloc, rule: 'placeholder', amount_cents: 1, contribution_count: 1 })),
    current_mark: mark, career_mark: career,
  };
  return { chamber, seat, money };
}

const dots = [
  dot('H', 'Democrat', ['aipac'], 'not_clean'),
  dot('H', 'Republican', ['corporate_pac'], 'not_clean'),
  dot('S', 'Independent', [], 'clean', 'clean'),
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

  test('Mark chips split Clean (either mark) from Dirty, and a seat with no money matches neither', () => {
    const filters = noFilters();
    filters.mark.add('clean');
    expect(dots.map((item) => matches(item, filters))).toEqual([false, false, true, false]);
    filters.mark.add('dirty');
    expect(dots.map((item) => matches(item, filters))).toEqual([true, true, true, false]);
  });

  test('People-funded lights seats with 90% or more from individuals, beside their Clean or Dirty chip', () => {
    const filters = noFilters();
    filters.mark.add('people');
    // Each placeholder seat with money has $1 from individuals and nothing from committees.
    expect(dots.map((item) => matches(item, filters))).toEqual([true, true, true, false]);
  });

});

describe('the Color by switch', () => {
  test('Clean colors each seat by its mark, with Career Clean winning over Clean', () => {
    const marks = [...dots, dot('H', 'Democrat', [], 'clean', 'not_clean')];
    expect(marks.map(cleanShade)).toEqual(['mark-not', 'mark-not', 'mark-career', 'seat-empty', 'mark-clean']);
    expect(keyLine(marks, 'clean')).toBe(
      '1 ringed: Career Clean, 1 solid: Clean this term, 2 grey: Dirty, 1 outline: no money filed.',
    );
  });

  test('Dirty shades Dirty seats in thirds by corporate PAC and AIPAC money, and fades the rest', () => {
    const cents = (amount: number, blocs: string[]): Dot => {
      const seat = dot('H', 'Democrat', blocs, 'not_clean');
      return { ...seat, money: { ...(seat.money as ExploreSeat), blocs: blocs.map((bloc) => ({
        bloc, rule: 'placeholder', amount_cents: amount, contribution_count: 1,
      })) } };
    };
    const seats = [
      cents(0, []), cents(500_000, ['aipac']), cents(10_000_000, ['corporate_pac', 'aipac']),
      cents(900_000, ['actblue']), dots[2], dots[3],
    ];
    expect(seats.map(blocCents)).toEqual([0, 500_000, 20_000_000, 0, 0, 0]);
    expect(seats.map(shadeFor('dirty', seats))).toEqual(['nc-1', 'nc-2', 'nc-3', 'nc-1', 'nc-clean', 'seat-empty']);
    expect(keyLine(seats, 'dirty')).toBe(
      'Darker means more corporate PAC and AIPAC money this cycle: 1 dark (over $5K), 1 middle (over $0), ' +
      '2 light ($0), 1 faint: Clean, 1 outline: no money filed. ' +
      'A light seat may be Dirty another way, such as outside spending or an earlier cycle.',
    );
  });

  test('the picked color is pressed', () => {
    expect(renderColorBy('clean')).toContain('data-color-by="clean" aria-pressed="true"');
    expect(renderColorBy('clean')).toContain('data-color-by="party" aria-pressed="false"');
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

describe('memberRows', () => {
  const named = [
    { ...dots[0], seat: { ...dots[0].seat, seat: 'XX-01', candidate_id: 'H6XX01001', name: 'Alex <Placeholder>' } },
    { ...dots[1], money: { ...(dots[1].money as ExploreSeat), committee_contributions_cents: 500 } },
    dots[3],
  ];

  test('lists the matching seats, most money first, blanks last with a dash', () => {
    const html = memberRows(named, noFilters(), 50);
    expect(html.indexOf('XX-01 · Republican')).toBeLessThan(html.indexOf('XX-01 · Democrat'));
    expect(html).toContain('Not decided yet');
    expect(html).toContain('>—<');
  });

  test('a seat with a candidate links to its member page, names escaped', () => {
    const html = memberRows(named, noFilters(), 50);
    expect(html).toContain('href="/receipts/app/profile?id=H6XX01001"');
    expect(html).toContain('Alex &#60;Placeholder&#62; ›');
  });

  test('shows a page at a time', () => {
    const html = memberRows(named, noFilters(), 1);
    expect(html).toContain('Show 2 more of 3');
  });
});
