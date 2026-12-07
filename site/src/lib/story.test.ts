import { describe, expect, test } from 'vitest';
import { arcPoints, gridPoints, partyCaption, partyShade, renderPicture, storyDots, storySteps, VIEW_HEIGHT, VIEW_WIDTH } from './story';
import type { SeatLine, StoryScreen } from './screens.generated';

// Placeholder seats and people, not real filings.
function seat(overrides: Partial<SeatLine>): SeatLine {
  return {
    seat: 'XX-01', party: 'Democrat', caucus: null, name: 'Alex Placeholder', candidate_id: 'H6XX01001',
    basis: 'sworn', money_matched: true, current_mark: 'clean', current_years: '2025-2026', career_mark: 'not_clean',
    ...overrides,
  };
}

function many(count: number, overrides: Partial<SeatLine>): SeatLine[] {
  return Array.from({ length: count }, (_, i) => seat({ seat: `XX-${i}`, ...overrides }));
}

const screen: StoryScreen = {
  schema: 'story/2', filed_thru: '2026-11-30', summary_as_of: null, results_as_of: null, figures: [], parties: [],
  individual_cents: null, committee_cents: null, blocs: [], credits: [],
  congresses: [
    { congress: 119, chamber: 'H', seats: many(3, { party: 'Republican' }), figures: [] },
    {
      congress: 120, chamber: 'H',
      seats: [...many(2, {}), ...many(3, { party: 'Republican' }), seat({ party: null, name: null, candidate_id: null })],
      figures: [],
    },
    { congress: 120, chamber: 'S', seats: [seat({}), seat({ party: 'Independent', caucus: 'Democrat' }), seat({ party: 'Republican' })], figures: [] },
  ],
};

describe('storyDots', () => {
  test('takes the House then the Senate of the 120th, one dot per seat', () => {
    const dots = storyDots(screen);
    expect(dots.map((dot) => dot.chamber).join('')).toBe('HHHHHHSSS');
  });
});

describe('layouts', () => {
  test('a full House and Senate fit inside the picture in every step', () => {
    const dots = storyDots({
      ...screen,
      congresses: [
        { congress: 120, chamber: 'H', seats: many(435, {}), figures: [] },
        { congress: 120, chamber: 'S', seats: many(100, {}), figures: [] },
      ],
    });
    for (const step of storySteps(dots)) {
      const points = step.layout(dots);
      expect(points).toHaveLength(535);
      for (const p of points) {
        expect(p.x).toBeGreaterThanOrEqual(2);
        expect(p.x).toBeLessThanOrEqual(VIEW_WIDTH - 2);
        expect(p.y).toBeGreaterThanOrEqual(2);
        expect(p.y).toBeLessThanOrEqual(VIEW_HEIGHT - 2);
      }
    }
  });

  test('grids fill row by row', () => {
    expect(gridPoints(3, 2, 0, 0, 10)).toEqual([{ x: 0, y: 0 }, { x: 10, y: 0 }, { x: 0, y: 10 }]);
  });

  test('a one-seat arc sits at the top of its circle', () => {
    expect(arcPoints(1, 1, { x: 50, y: 100 }, 40)).toEqual([{ x: 50, y: 60 }]);
  });
});

describe('party step', () => {
  test('counts each chamber by party as filed and keeps open seats apart', () => {
    expect(partyCaption(storyDots(screen))).toContain(
      'House: 2 Democratic, 3 Republican, 1 not decided yet. Senate: 1 Democratic, 1 Republican, 1 independent.',
    );
  });

  test('shades independents grey even when they caucus with a party', () => {
    const [, independent] = storyDots(screen).filter((dot) => dot.chamber === 'S');
    expect(partyShade(independent)).toBe('seat-other');
  });
});

describe('renderPicture', () => {
  test('escapes names in each dot title', () => {
    const dots = storyDots({
      ...screen,
      congresses: [{ congress: 120, chamber: 'H', seats: [seat({ name: 'Drew <Placeholder>' })], figures: [] }],
    });
    expect(renderPicture(dots, storySteps(dots)[0])).toContain('Drew &#60;Placeholder&#62;');
  });
});
