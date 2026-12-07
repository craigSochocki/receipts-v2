// The funding story (SPEC.md, Door 1): one picture of every seat that moves as the visitor scrolls.
// Pure builders so the tests can read the layout and captions without a browser. One dot per seat (Craig, Dec 7).

import { seatPoints } from './congress';
import { money, number } from './format';
import { escapeHtml } from './member-receipt';
import type { CongressLine, ExploreScreen, ExploreSeat, SeatLine, StoryScreen } from './screens.generated';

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
  money: ExploreSeat | null; // the seat's line in explore.json, when that file loaded
}

export interface Step {
  caption: string;
  layout: (dots: Dot[]) => Point[];
  shade: (dot: Dot) => string;
  size?: (dot: Dot) => number; // a scale on the dot's base radius; 1 when left out
  figure?: string[]; // the big figures above the picture, one per line
}

// explore.json only joins when it describes the same Congress as the story.
export function storyDots(screen: StoryScreen, explore: ExploreScreen | null = null, congress = STORY_CONGRESS): Dot[] {
  const line = (chamber: 'H' | 'S'): CongressLine | undefined =>
    screen.congresses.find((item) => item.congress === congress && item.chamber === chamber);
  const seats = explore?.congress === congress ? explore.seats : [];
  const money = new Map(seats.map((item) => [`${item.chamber}:${item.seat}`, item]));
  return (['H', 'S'] as const).flatMap((chamber) =>
    (line(chamber)?.seats ?? []).map((seat) => ({ chamber, seat, money: money.get(`${chamber}:${seat.seat}`) ?? null })),
  );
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

// The money steps (4 to 6) read explore.json: this cycle's itemized gifts from people, and gifts from committees.

function baseRadius(dot: Dot): number {
  return dot.chamber === 'H' ? 2.4 : 2.9;
}

// What a seat's holder or winner raised this cycle; null when nothing is filed, so it never reads as $0.
export function raised(dot: Dot): number | null {
  const line = dot.money;
  if (line === null) return null;
  if (line.individual_itemized_cents === null && line.committee_contributions_cents === null) return null;
  return (line.individual_itemized_cents ?? 0) + (line.committee_contributions_cents ?? 0);
}

export const LARGEST_RADIUS = 5;
const SMALLEST_RADIUS = 0.6;
const RING_RADIUS = 1.4;

// A dot's area follows its money, House and Senate on one scale; the seat that raised most gets LARGEST_RADIUS.
export function moneySize(dots: Dot[]): (dot: Dot) => number {
  const top = Math.max(0, ...dots.map(raised).filter((total): total is number => total !== null));
  return (dot) => {
    const total = raised(dot);
    const radius = total === null || top === 0 ? RING_RADIUS : Math.max(SMALLEST_RADIUS, LARGEST_RADIUS * Math.sqrt(total / top));
    return Math.round((radius / baseRadius(dot)) * 100) / 100;
  };
}

// A seat with nothing filed is a grey ring; the rest keep their party's color.
export function moneyShade(dot: Dot): string {
  return raised(dot) === null ? 'seat-empty' : partyShade(dot);
}

// Rings raised more from people than from committees; solid dots raised more from committees.
export function sourceShade(dot: Dot): string {
  if (raised(dot) === null) return 'seat-empty';
  return mostlyPeople(dot) ? `${partyShade(dot)} hollow` : partyShade(dot);
}

function mostlyPeople(dot: Dot): boolean {
  const line = dot.money as ExploreSeat;
  return (line.individual_itemized_cents ?? 0) >= (line.committee_contributions_cents ?? 0);
}

function sum(values: (number | null)[]): number {
  return values.reduce<number>((total, value) => total + (value ?? 0), 0);
}

const PARTY_NAMES: [string, string][] = [['Democrat', 'Democrats'], ['Republican', 'Republicans']];

export function partyMoney(dots: Dot[]): { name: string; cents: number }[] {
  const funded = dots.filter((dot) => raised(dot) !== null);
  const lines = PARTY_NAMES.map(([party, name]) => ({
    name,
    cents: sum(funded.filter((dot) => dot.seat.party === party).map(raised)),
  }));
  const others = funded.filter((dot) => dot.seat.party !== 'Democrat' && dot.seat.party !== 'Republican');
  if (others.length > 0) lines.push({ name: 'Independents', cents: sum(others.map(raised)) });
  return lines;
}

function moneySteps(dots: Dot[]): Step[] {
  const funded = dots.filter((dot) => raised(dot) !== null);
  const total = sum(funded.map(raised));
  const size = moneySize(dots);
  const parties = partyMoney(dots);
  const [democrats, republicans] = parties;
  const ahead = democrats.cents >= republicans.cents ? democrats : republicans;
  const behind = ahead === democrats ? republicans : democrats;
  const people = sum(funded.map((dot) => dot.money?.individual_itemized_cents ?? null));
  const committees = sum(funded.map((dot) => dot.money?.committee_contributions_cents ?? null));
  const fromCommittees = funded.filter((dot) => !mostlyPeople(dot)).length;
  return [
    {
      caption: `Together, the people who hold or won these seats raised ${money(total)} in the 2025–26 cycle, ` +
        'from people listed by name in their filings and from committees. Bigger dots raised more. ' +
        'Grey rings have nothing filed yet. Gifts under $200 aren\'t listed by name, so they aren\'t counted, ' +
        'and senators not up until 2028 or 2030 raise less this cycle.',
      layout: seated,
      shade: moneyShade,
      size,
      figure: [money(total)],
    },
    {
      caption: `Not evenly. ${parties.map((line) => `${line.name} raised ${money(line.cents)}`).join('; ')}. ` +
        `${ahead.name} raised ${money(ahead.cents - behind.cents)} more.`,
      layout: seated,
      shade: moneyShade,
      size,
      figure: parties.map((line) => `${line.name} ${money(line.cents)}`),
    },
    {
      caption: 'Where it came from. Rings raised more from people than from committees. Solid dots raised more ' +
        'from committees, such as PACs (groups that pool money to give to candidates) and party committees. ' +
        `${number(fromCommittees)} of ${number(funded.length)} seats with money raised more from committees.`,
      layout: seated,
      shade: sourceShade,
      size,
      figure: [`People ${money(people)}`, `Committees ${money(committees)}`],
    },
  ];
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
    // The money steps join only when explore.json loaded and something is filed.
    ...(dots.some((dot) => raised(dot) !== null) ? moneySteps(dots) : []),
  ];
}

function dotTitle(dot: Dot): string {
  const total = raised(dot);
  return `${dot.seat.seat}: ${dot.seat.name ?? 'not decided yet'}${dot.seat.party ? `, ${dot.seat.party}` : ''}` +
    (total === null ? '' : `, raised ${money(total)}`);
}

function transform(point: Point, scale: number): string {
  return `translate(${point.x}px,${point.y}px)` + (scale === 1 ? '' : ` scale(${scale})`);
}

export function renderPicture(dots: Dot[], step: Step): string {
  const points = step.layout(dots);
  const circles = dots.map((dot, i) =>
    `<circle r="${baseRadius(dot)}" class="${step.shade(dot)}" ` +
      `style="transform:${transform(points[i], step.size?.(dot) ?? 1)}"><title>${escapeHtml(dotTitle(dot))}</title></circle>`,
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

export function renderFigure(step: Step): string {
  return (step.figure ?? []).map((line) => `<div>${escapeHtml(line)}</div>`).join('');
}

export function applyStep(svg: SVGSVGElement, dots: Dot[], step: Step): void {
  const points = step.layout(dots);
  svg.querySelectorAll('circle').forEach((circle, i) => {
    circle.style.transform = transform(points[i], step.size?.(dots[i]) ?? 1);
    circle.setAttribute('class', step.shade(dots[i]));
  });
}
