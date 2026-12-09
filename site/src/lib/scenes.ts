// The scroll pages' scenes, declared as data (the scrollytelling skill's scene contract, working
// pattern 5): every beat on the Start Here page and the Floor course is a scene with a stable id,
// the pinned panel it activates, and the still it shows when no scroll drives it — the no-JS
// stacked fallback and the reduced-motion path both land on that still. The pages render their
// panels and beats from these lists and their scroll controllers consume them, so scene order
// lives in exactly one place per page. The trigger bands are named here, once: no observer
// margin is written inline in a page again.

import { floorLevelPages, type LevelPage } from './learn';

// The band a beat must cross to own the pinned zone: the middle slice of the viewport.
export const BEAT_BAND = { rootMargin: '-45% 0px -45% 0px' } as const;

// The wider band in which a beat's end counts as seen, for the progress tick.
export const TICK_BAND = { rootMargin: '-30% 0px -30% 0px' } as const;

export interface ScrollScene {
  id: string; // the beat's data-beat value and its panel's data-visual-for value
  staticFrame: string; // what the scene shows as a still, in words
}

export interface FloorScene extends ScrollScene {
  slug: string; // the level's slug: the step label counts scenes, the tick id is `floor/<slug>`
}

// The Floor course's scroll order: the shared levels, then the fork — House path first, Senate
// path second (design decision Q2) — then the shared last level.
export const FLOOR_SCROLL_ORDER = ['01', '02', '03', '04', '05', '06h', '07h', '06s', '07s', '08'] as const;

function floorStaticFrame(level: LevelPage): string {
  switch (level.visual?.kind) {
    case 'dots':
      return 'The vote chart with every dot grey; the result waits for the guess, and the beat text carries the outcome.';
    case 'dots-pair':
      return 'Both chambers’ vote charts side by side, every dot grey; the beat text carries both outcomes.';
    case 'dots-sequence':
      return 'The bill path at the rules step; the vote charts sit in the beat below, every dot grey.';
    default:
      return 'The bill path with its marker on this level’s step.';
  }
}

export const floorScenes: FloorScene[] = FLOOR_SCROLL_ORDER.map((slug) => {
  const level = floorLevelPages.find((page) => page.slug === slug);
  if (level === undefined) throw new Error(`no level page for scroll scene ${slug}`);
  return { id: slug, slug, staticFrame: floorStaticFrame(level) };
});

// Start Here's five beats, in reading order.
export const startScenes: ScrollScene[] = [
  { id: 'layers', staticFrame: 'The grid of three layers against the three jobs: make, enforce, judge.' },
  { id: 'federal', staticFrame: 'Three boxes: Congress makes the laws, the President carries them out, the federal courts settle arguments.' },
  { id: 'bill', staticFrame: 'The bill card: a written idea for a law — a draft, not a law yet.' },
  { id: 'road', staticFrame: 'The road strip with the marker on Introduced, the start of the trip.' },
  { id: 'doors', staticFrame: 'The road strip with the marker on the President, the end of the trip.' },
];
