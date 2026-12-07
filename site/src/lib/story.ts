// The funding story (SPEC.md, Door 1): one picture of every seat that moves as the visitor scrolls.
// Pure builders so the tests can read the layout and captions without a browser. One dot per seat (Craig, Dec 7).

import { seatPoints } from './congress';
import { number } from './format';
import { escapeHtml } from './member-receipt';
import type { CongressLine, SeatLine, StoryScreen } from './screens.generated';

// The app goes public after January 3, so the story draws the Congress sworn in that day.
export const STORY_CONGRESS = 120;
export const VIEW_WIDTH = 320;
export const VIEW_HEIGHT = 190;

export interface Point {
  x: number;
  y: number;
}

export interface Dot {
  chamber: 'H' | 'S';
  seat: SeatLine;
}

export interface Step {
  caption: string;
  layout: (dots: Dot[]) => Point[];
  shade: (dot: Dot) => string;
}

export function storyDots(screen: StoryScreen, congress = STORY_CONGRESS): Dot[] {
  const line = (chamber: 'H' | 'S'): CongressLine | undefined =>
    screen.congresses.find((item) => item.congress === congress && item.chamber === chamber);
  return (['H', 'S'] as const).flatMap((chamber) => (line(chamber)?.seats ?? []).map((seat) => ({ chamber, seat })));
}

export function gridPoints(count: number, columns: number, x0: number, y0: number, gap: number): Point[] {
  return Array.from({ length: count }, (_, i) => ({ x: x0 + (i % columns) * gap, y: y0 + Math.floor(i / columns) * gap }));
}

// congress.ts lays a chamber out in a 200 by 100 box; this moves it to its own center and radius.
export function arcPoints(count: number, rows: number, center: Point, radius: number): Point[] {
  const scale = radius / 95;
  return seatPoints(count, rows).map((p) => ({
    x: round(center.x + (p.x - 100) * scale),
    y: round(center.y + (p.y - 100) * scale),
  }));
}

function round(n: number): number {
  return Math.round(n * 10) / 10;
}

function byChamber(dots: Dot[], place: (chamber: 'H' | 'S', count: number) => Point[]): Point[] {
  const house = dots.filter((dot) => dot.chamber === 'H');
  const senate = dots.filter((dot) => dot.chamber === 'S');
  return [...place('H', house.length), ...place('S', senate.length)];
}

const lineUp = (dots: Dot[]): Point[] =>
  byChamber(dots, (chamber, count) =>
    chamber === 'H' ? gridPoints(count, 29, 14, 40, 6.6) : gridPoints(count, 10, 236, 40, 7),
  );

const seated = (dots: Dot[]): Point[] =>
  byChamber(dots, (chamber, count) =>
    chamber === 'H'
      ? arcPoints(count, 12, { x: 108, y: 176 }, 104)
      : arcPoints(count, 5, { x: 268, y: 176 }, 48),
  );

const plain = (): string => 'seat-plain';
// Independents stay grey here even when they caucus with a party; seating order already puts them beside it.
export function partyShade(dot: Dot): string {
  if (dot.seat.party === null) return 'seat-empty';
  if (dot.seat.party === 'Democrat') return 'seat-dem';
  if (dot.seat.party === 'Republican') return 'seat-rep';
  return 'seat-other';
}

function chamberCounts(dots: Dot[], chamber: 'H' | 'S', name: string): string {
  const seats = dots.filter((dot) => dot.chamber === chamber).map((dot) => dot.seat);
  const count = (keep: (seat: SeatLine) => boolean): number => seats.filter(keep).length;
  const parts = [
    `${number(count((seat) => seat.party === 'Democrat'))} Democratic`,
    `${number(count((seat) => seat.party === 'Republican'))} Republican`,
  ];
  const others = count((seat) => seat.party !== null && seat.party !== 'Democrat' && seat.party !== 'Republican');
  if (others > 0) parts.push(`${number(others)} independent`);
  const open = count((seat) => seat.party === null);
  if (open > 0) parts.push(`${number(open)} not decided yet`);
  return `${name}: ${parts.join(', ')}`;
}

export function partyCaption(dots: Dot[]): string {
  return 'Each seat belongs to a party: blue for Democrats, red for Republicans, grey for independents, ' +
    'who sit beside the party they caucus with. ' +
    `${chamberCounts(dots, 'H', 'House')}. ${chamberCounts(dots, 'S', 'Senate')}.`;
}

export function storySteps(dots: Dot[]): Step[] {
  const house = dots.filter((dot) => dot.chamber === 'H').length;
  const senate = dots.length - house;
  return [
    {
      caption: `You vote for these seats. ${number(house)} in the House, elected every two years. ` +
        `${number(senate)} in the Senate, elected every six. Each dot is one seat.`,
      layout: lineUp,
      shade: plain,
    },
    { caption: 'This is how they sit: the House on the left, the Senate on the right.', layout: seated, shade: plain },
    { caption: partyCaption(dots), layout: seated, shade: partyShade },
  ];
}

function dotTitle(dot: Dot): string {
  return `${dot.seat.seat}: ${dot.seat.name ?? 'not decided yet'}${dot.seat.party ? `, ${dot.seat.party}` : ''}`;
}

export function renderPicture(dots: Dot[], step: Step): string {
  const points = step.layout(dots);
  const circles = dots.map((dot, i) =>
    `<circle r="${dot.chamber === 'H' ? 2.4 : 2.9}" class="${step.shade(dot)}" ` +
      `style="transform:translate(${points[i].x}px,${points[i].y}px)"><title>${escapeHtml(dotTitle(dot))}</title></circle>`,
  );
  return `<svg id="story-picture" viewBox="0 0 ${VIEW_WIDTH} ${VIEW_HEIGHT}" role="img" ` +
    `aria-label="Every seat in Congress, one dot each">${circles.join('')}</svg>`;
}

export function renderSteps(steps: Step[], total: number): string {
  return steps.map((step, i) =>
    `<section class="step" data-step="${i}"><div class="cap"><div class="stepno">Step ${i + 1} of ${total}</div>` +
      `${escapeHtml(step.caption)}</div></section>`,
  ).join('');
}

export function applyStep(svg: SVGSVGElement, dots: Dot[], step: Step): void {
  const points = step.layout(dots);
  svg.querySelectorAll('circle').forEach((circle, i) => {
    circle.style.transform = `translate(${points[i].x}px,${points[i].y}px)`;
    circle.setAttribute('class', step.shade(dots[i]));
  });
}
