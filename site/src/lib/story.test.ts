import { describe, expect, test } from 'vitest';
import {
  arcPoints, clusters, gridPoints, groupOf, LARGEST_RADIUS, moneySize, partyCaption, partyMoney, partyShade, raised, renderFigure,
  renderPicture, renderSteps, sourceShade, storyDots, storySteps, VIEW_HEIGHT, VIEW_WIDTH,
} from './story';
import type { ExploreScreen, ExploreSeat, SeatLine, StoryScreen } from './screens.generated';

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

// Placeholder money for the placeholder seats, not real filings.
const moneyScreen: StoryScreen = {
  ...screen,
  congresses: [
    {
      congress: 120, chamber: 'H',
      seats: [
        seat({ seat: 'XX-01' }),
        seat({ seat: 'XX-02', party: 'Republican' }),
        seat({ seat: 'XX-03', party: null, name: null, candidate_id: null }),
      ],
      figures: [],
    },
    { congress: 120, chamber: 'S', seats: [seat({ seat: 'XX-S1', party: 'Independent' })], figures: [] },
  ],
};

function line(chamber: string, seatName: string, individual: number | null, committee: number | null): ExploreSeat {
  return {
    chamber, seat: seatName, party: null, caucus: null, name: null, candidate_id: null,
    individual_itemized_cents: individual, individual_unitemized_cents: null, aipac_earmark_cents: null, committee_contributions_cents: committee, blocs: [],
    current_mark: null, career_mark: null,
  };
}

const explore: ExploreScreen = {
  schema: 'explore/1', filed_thru: '2026-11-30', summary_as_of: null, congress: 120, figures: [],
  seats: [
    line('H', 'XX-01', 300_000_00, 100_000_00),
    line('H', 'XX-02', 50_000_00, 350_000_00),
    line('H', 'XX-03', null, null),
    line('S', 'XX-S1', 1_600_000_00, null),
  ],
};

describe('money steps', () => {
  const dots = storyDots(moneyScreen, explore);

  test('each dot takes its own seat line from explore.json, by chamber and seat', () => {
    expect(dots.map(raised)).toEqual([400_000_00, 400_000_00, null, 1_600_000_00]);
  });

  test('explore.json for another Congress joins nothing, and the story stops at the party step', () => {
    const other = storyDots(moneyScreen, { ...explore, congress: 119 });
    expect(other.every((dot) => dot.money === null)).toBe(true);
    expect(storySteps(other)).toHaveLength(3);
    expect(storySteps(dots)).toHaveLength(11);
  });

  test('area follows money on one scale for both chambers, and nothing filed is a small ring', () => {
    const size = moneySize(dots);
    expect(size(dots[3]) * 2.9).toBeCloseTo(LARGEST_RADIUS, 1);
    expect(size(dots[0]) * 2.4).toBeCloseTo(LARGEST_RADIUS / 2, 1);
    expect(size(dots[2]) * 2.4).toBeCloseTo(1.4, 1);
  });

  test('step 4 totals every seat with money and never counts a blank as zero', () => {
    const step = storySteps(dots)[3];
    expect(step.caption).toContain('raised $2,400,000 in the 2025–26 cycle');
    expect(step.shade(dots[2])).toBe('seat-empty');
    expect(renderFigure(step)).toBe('<div>$2,400,000</div>');
  });

  test('step 5 adds up money by party as filed, independents apart', () => {
    expect(partyMoney(dots)).toEqual([
      { name: 'Democrats', cents: 400_000_00 },
      { name: 'Republicans', cents: 400_000_00 },
      { name: 'Independents', cents: 1_600_000_00 },
    ]);
  });

  test('step 6 draws a ring for mostly people and a solid dot for mostly committees', () => {
    expect(sourceShade(dots[0])).toBe('seat-dem hollow');
    expect(sourceShade(dots[1])).toBe('seat-rep');
    expect(sourceShade(dots[2])).toBe('seat-empty');
    const step = storySteps(dots)[5];
    expect(step.caption).toContain('1 of 3 seats with money raised more from committees.');
    expect(step.figure).toEqual(['People $1,950,000', 'Committees $450,000']);
  });
});

function withBloc(base: ExploreSeat, ...blocs: string[]): ExploreSeat {
  return {
    ...base,
    blocs: blocs.map((bloc) => ({ bloc, rule: 'placeholder rule', amount_cents: 5_000_00, contribution_count: 1 })),
  };
}

describe('bloc steps', () => {
  const blocExplore: ExploreScreen = {
    ...explore,
    seats: [
      withBloc(line('H', 'XX-01', 300_000_00, 100_000_00), 'aipac', 'corporate_pac'),
      withBloc(line('H', 'XX-02', 50_000_00, 350_000_00), 'corporate_pac'),
      line('H', 'XX-03', null, null),
      line('S', 'XX-S1', 1_600_000_00, null),
    ],
  };
  const dots = storyDots(moneyScreen, blocExplore);

  test('any AIPAC PAC money puts a seat in that group, ahead of corporate PACs', () => {
    expect(dots.map(groupOf)).toEqual(['aipac', 'corporate', 'none', 'other']);
  });

  test('steps 7 and 9 are labeled placeholders, and step 8 names both blocs with their totals', () => {
    const steps = storySteps(dots);
    expect(steps.map((step) => step.placeholder === true)).toEqual(
      [false, false, false, false, false, false, true, false, true, false, false],
    );
    expect(steps[7].caption).toContain('1 seat took money from AIPAC\'s PAC (1 Democratic, 0 Republican)');
    expect(steps[7].figure).toEqual(["AIPAC's PAC $5,000", 'Corporate PACs $10,000']);
    expect(steps[7].labels?.map((label) => label.text)).toEqual(['AIPAC', 'Corporate PACs', 'Other money', 'Nothing filed']);
    expect(renderSteps(steps, 11)).toContain('Step 7 of 11 · coming soon');
    expect(renderSteps(steps, 11)).toContain('data-bloc="aipac"');
  });

  test('step 9 is a real step with a carousel once bills are published', () => {
    const step = storySteps(dots, true)[8];
    expect(step.placeholder).toBe(false);
    expect(step.carousel).toBe(true);
    expect(renderSteps(storySteps(dots, true), 11)).toContain('id="story-carousel"');
    expect(renderSteps(storySteps(dots), 11)).not.toContain('id="story-carousel"');
  });

  test('step 11 asks the question and links to the verdict', () => {
    const steps = storySteps(dots);
    expect(steps[10].caption).toContain('Does my politician deserve another term?');
    expect(renderSteps(steps, 11)).toContain('<a class="lnk" href="/receipts/app/verdict">Find out ›</a>');
  });

  test('step 10 seats each chamber in group order', () => {
    const step = storySteps(dots)[9];
    expect(step.shade(dots[0])).toBe('bloc-aipac');
    expect(step.shade(dots[2])).toBe('bloc-none');
  });

  test('a full Congress of mixed groups packs inside the picture, labels too', () => {
    const groups = ['aipac', 'corporate_pac', '', ''];
    const full: StoryScreen = {
      ...screen,
      congresses: [
        { congress: 120, chamber: 'H', seats: Array.from({ length: 435 }, (_, i) => seat({ seat: `H-${i}` })), figures: [] },
        { congress: 120, chamber: 'S', seats: Array.from({ length: 100 }, (_, i) => seat({ seat: `S-${i}` })), figures: [] },
      ],
    };
    const money: ExploreScreen = {
      ...explore,
      seats: [
        ...Array.from({ length: 435 }, (_, i) =>
          i % 4 === 3 ? line('H', `H-${i}`, null, null) : withBloc(line('H', `H-${i}`, 1_00, 1_00), ...[groups[i % 4]].filter(Boolean))),
        ...Array.from({ length: 100 }, (_, i) => withBloc(line('S', `S-${i}`, 1_00, 1_00), 'corporate_pac')),
      ],
    };
    const fullDots = storyDots(full, money);
    const steps = storySteps(fullDots);
    expect(steps).toHaveLength(11);
    for (const step of steps) {
      for (const p of [...step.layout(fullDots), ...(step.labels ?? [])]) {
        expect(p.x).toBeGreaterThanOrEqual(2);
        expect(p.x).toBeLessThanOrEqual(VIEW_WIDTH - 2);
        expect(p.y).toBeGreaterThanOrEqual(2);
        expect(p.y).toBeLessThanOrEqual(VIEW_HEIGHT - 2);
      }
    }
    expect(clusters(fullDots).gap).toBeGreaterThan(2);
  });
});
