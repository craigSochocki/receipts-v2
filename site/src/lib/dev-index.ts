// The hidden developer index at /dev. Each dev page marks itself with one comment line in its frontmatter:
//   // @dev Area | Link text | Short note
// so a new dev page shows up on the index without anyone editing it. Learn toys come from the course steps.
import type { Step } from './learn-course/steps';

export interface DevLink {
  area: string;
  href: string;
  label: string;
  note: string;
}

const MARKER = /^\s*\/\/\s*@dev\s+(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*$/m;

// "./receipts/review.astro" or "../pages/receipts/review.astro" -> "/receipts/review"; index pages map to their folder.
export function routeFor(file: string): string {
  const route = file
    .replace(/^(.*\/pages\/|\.\/)/, '/')
    .replace(/\.astro$/, '')
    .replace(/\/index$/, '');
  return route === '' ? '/' : route;
}

export function devLinkFrom(file: string, source: string): DevLink | null {
  const match = MARKER.exec(source);
  if (!match) return null;
  const [, area, label, note] = match;
  return { area, href: routeFor(file), label, note };
}

// The first step of each toy, linked by its step number (/learn#step-N opens the course there).
export function learnToyLinks(steps: Step[]): DevLink[] {
  const seen = new Set<string>();
  const links: DevLink[] = [];
  for (const step of steps) {
    if (!step.toy || seen.has(step.toy)) continue;
    seen.add(step.toy);
    links.push({ area: 'Learn', href: `/learn#step-${step.n}`, label: step.h, note: `Toy "${step.toy}", step ${step.n}.` });
  }
  return links;
}

export function groupByArea(links: DevLink[]): [string, DevLink[]][] {
  const groups = new Map<string, DevLink[]>();
  for (const link of links) groups.set(link.area, [...(groups.get(link.area) ?? []), link]);
  return [...groups.entries()];
}
