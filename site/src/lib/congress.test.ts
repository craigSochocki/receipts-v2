import { describe, expect, test } from 'vitest';
import { renderCongress, seatClass, seatPoints } from './congress';
import type { SeatLine, StoryScreen } from './screens.generated';

// Placeholder seats and people, not real filings.
function seat(overrides: Partial<SeatLine>): SeatLine {
  return {
    seat: 'XX-01', party: 'Democrat', caucus: null, name: 'Alex Placeholder', candidate_id: 'H6XX01001',
    basis: 'sworn', money_matched: true, current_mark: 'clean', current_years: '2025-2026', career_mark: 'not_clean',
    ...overrides,
  };
}

const screen: StoryScreen = {
  schema: 'story/2',
  filed_thru: '2026-11-30',
  summary_as_of: null,
  results_as_of: '2026-11-20T17:16:06Z',
  figures: [],
  parties: [],
  individual_cents: null,
  committee_cents: null,
  blocs: [],
  congresses: [
    { congress: 119, chamber: 'H', seats: [seat({})], figures: [{ key: 'seats:Democrat', label: 'Seats, Democrat', value: 1 }] },
    {
      congress: 120,
      chamber: 'S',
      seats: [
        seat({ seat: 'XX-S1', name: 'Drew <Placeholder>', basis: 'called', money_matched: false, current_mark: null, current_years: null, career_mark: null }),
        seat({ seat: 'XX-S2', party: null, name: null, candidate_id: null, basis: 'not_decided', current_mark: null, current_years: null, career_mark: null }),
      ],
      figures: [
        { key: 'seats:Democrat', label: 'Seats, Democrat', value: 1 },
        { key: 'current:clean', label: 'Clean: clean', value: 0 },
        { key: 'career:no_money', label: 'Career Clean: no money', value: null },
      ],
    },
  ],
  credits: [
    { text: 'Election results: Call the Map, CC BY 4.0', url: 'https://www.callthemap.com/results' },
    { text: 'Some results: civicAPI', url: null },
  ],
};

describe('seatPoints', () => {
  test('places every seat inside the half circle', () => {
    for (const [count, rows] of [[435, 12], [100, 5], [3, 5], [1, 1]]) {
      const points = seatPoints(count, rows);
      expect(points).toHaveLength(count);
      for (const { x, y } of points) {
        expect(x).toBeGreaterThanOrEqual(0);
        expect(x).toBeLessThanOrEqual(200);
        expect(y).toBeGreaterThanOrEqual(0);
        expect(y).toBeLessThanOrEqual(100);
      }
    }
  });

  test('reads left to right, so seating order becomes wedges', () => {
    const points = seatPoints(100, 5);
    expect(points[0].x).toBeLessThan(points[50].x);
    expect(points[50].x).toBeLessThan(points[99].x);
  });
});

describe('seatClass', () => {
  test('shades by caucus first, then by mark', () => {
    expect(seatClass(seat({ party: 'Independent', caucus: 'Democrat' }), 'party')).toBe('seat-dem');
    expect(seatClass(seat({ party: 'Republican' }), 'party')).toBe('seat-rep');
    expect(seatClass(seat({ party: 'Independent' }), 'party')).toBe('seat-other');
    expect(seatClass(seat({ party: null }), 'party')).toBe('seat-empty');
    expect(seatClass(seat({}), 'current')).toBe('seat-clean');
    expect(seatClass(seat({}), 'career')).toBe('seat-not-clean');
    expect(seatClass(seat({ career_mark: null }), 'career')).toBe('seat-empty');
  });
});

describe('renderCongress', () => {
  const html = renderCongress(screen);

  test('draws both Congresses, the 120th showing first', () => {
    expect(html).toContain('<section class="congress" data-congress="119" hidden>');
    expect(html).toContain('<section class="congress" data-congress="120">');
    expect(html).toContain('<h2>120th Congress</h2>');
    expect(html.match(/<svg class="hemicycle"/g)).toHaveLength(6);
  });

  test('lists each seat with its status, marks and years', () => {
    expect(html).toContain('<td><a href="/receipts/member?id=H6XX01001" rel="nofollow">Alex Placeholder</a></td><td>Democrat</td><td>sworn in</td><td>clean (2025-2026)</td><td>not clean</td>');
    expect(html).toContain('Drew &#60;Placeholder&#62; <i>money not matched yet</i>');
    expect(html).toContain('<td>XX-S2</td><td>—</td><td>—</td><td>not decided</td>');
    expect(html).toContain('0 winners certified, 1 called but not certified yet.');
  });

  test('shows figures with a dash for missing values', () => {
    expect(html).toContain('<li>Clean: clean: <b>0</b></li>');
    expect(html).toContain('<li>Career Clean: no money: <b>—</b></li>');
  });

  test('shows dates and credits', () => {
    expect(html).toContain('Results as of 2026-11-20');
    expect(html).toContain('<a href="https://www.callthemap.com/results">Election results: Call the Map, CC BY 4.0</a>');
    expect(html).toContain('<p class="receipt-about">Some results: civicAPI</p>');
  });
});
