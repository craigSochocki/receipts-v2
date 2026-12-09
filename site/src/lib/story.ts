// The funding story (SPEC.md, Door 1): one picture of every seat that moves as the visitor scrolls.
// Pure builders so the tests can read the layout and captions without a browser. One dot per seat (Craig, Dec 7).

import { renderBlocButtons } from './bloc-sheet';
import { seatPoints } from './congress';
import { money, number } from './format';
import { withTerms } from './glossary';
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
  labels?: Label[]; // names written into the picture
  link?: { href: string; label: string }; // a line under the caption that goes on to another page
  carousel?: boolean; // a step that holds the swipe-through of bills, filled in by the page
  placeholder?: boolean; // a step whose data isn't published yet: labeled, and the picture dimmed
  blocSheets?: boolean; // the step offers "Who took from" buttons that open a bloc in the sheet
}

export interface Label extends Point {
  text: string;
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


// Steps 7 to 11: the blocs. Two are published so far: gifts from AIPAC's PAC, and from PACs a corporation sponsors.
// The groups by shared top funders (step 7) and the votes (step 9) wait for their data and show as placeholders.

export type Group = 'aipac' | 'corporate' | 'other' | 'none';
export const GROUPS: Group[] = ['aipac', 'corporate', 'other', 'none'];
export const GROUP_LABELS: Record<Group, string> = {
  aipac: 'AIPAC', corporate: 'Corporate PACs', other: 'Other money', none: 'Nothing filed',
};

// A seat that took any AIPAC PAC money joins that group, even when corporate PACs gave too.
export function groupOf(dot: Dot): Group {
  if (raised(dot) === null) return 'none';
  const blocs = (dot.money as ExploreSeat).blocs.map((line) => line.bloc);
  if (blocs.includes('aipac')) return 'aipac';
  if (blocs.includes('corporate_pac')) return 'corporate';
  return 'other';
}

export function groupShade(dot: Dot): string {
  return `bloc-${groupOf(dot)}`;
}

const CLUSTER_TOP = 8;
const CLUSTER_HEIGHT = 158;
const CLUSTER_MIN_WIDTH = 46;
const CLUSTER_SPACE = 6;
const GOLDEN_ANGLE = 2.39996;

// Each group packed in its own round cluster, left to right in GROUPS order, sized to fit the picture.
export function clusters(dots: Dot[]): { points: Point[]; labels: Label[]; gap: number } {
  const groups = GROUPS.map((group) => ({ group, members: dots.flatMap((dot, i) => (groupOf(dot) === group ? [i] : [])) }))
    .filter((item) => item.members.length > 0);
  const roots = groups.map((item) => Math.sqrt(item.members.length));
  const widthFor = (gap: number): number[] => roots.map((root) => Math.max(CLUSTER_MIN_WIDTH, 2 * gap * root + 4));
  let gap = Math.min(4, CLUSTER_HEIGHT / (2 * Math.max(...roots)));
  while (gap > 0.5 && widthFor(gap).reduce((a, b) => a + b, 0) + CLUSTER_SPACE * (groups.length - 1) > VIEW_WIDTH - 4) {
    gap -= 0.1;
  }
  const widths = widthFor(gap);
  const used = widths.reduce((a, b) => a + b, 0) + CLUSTER_SPACE * (groups.length - 1);
  let left = (VIEW_WIDTH - used) / 2;
  const centerY = CLUSTER_TOP + CLUSTER_HEIGHT / 2;
  const points: Point[] = new Array(dots.length);
  const labels: Label[] = [];
  groups.forEach((item, k) => {
    const centerX = left + widths[k] / 2;
    item.members.forEach((index, j) => {
      const r = gap * Math.sqrt(j + 0.5);
      points[index] = { x: round(centerX + r * Math.cos(j * GOLDEN_ANGLE)), y: round(centerY + r * Math.sin(j * GOLDEN_ANGLE)) };
    });
    labels.push({ x: round(centerX), y: round(centerY + gap * roots[k] + 12), text: GROUP_LABELS[item.group] });
    left += widths[k] + CLUSTER_SPACE;
  });
  return { points, labels, gap };
}

// The seated chambers again, each in group order instead of party order, so each group fills a wedge.
export const wedges = (dots: Dot[]): Point[] => {
  const seats = seated(dots);
  const rank = (chamber: 'H' | 'S'): number[] =>
    dots.flatMap((dot, i) => (dot.chamber === chamber ? [i] : []))
      .sort((a, b) => GROUPS.indexOf(groupOf(dots[a])) - GROUPS.indexOf(groupOf(dots[b])) || a - b);
  const points: Point[] = new Array(dots.length);
  [...rank('H'), ...rank('S')].forEach((index, position) => {
    points[index] = seats[position];
  });
  return points;
};

function seats(count: number): string {
  return `${number(count)} ${count === 1 ? 'seat' : 'seats'}`;
}

function blocCents(dots: Dot[], bloc: string): number {
  return sum(dots.flatMap((dot) => (dot.money?.blocs ?? []).filter((line) => line.bloc === bloc).map((line) => line.amount_cents)));
}

function blocSteps(dots: Dot[], voted: boolean): Step[] {
  const packed = clusters(dots);
  const clusterSize = (dot: Dot): number => Math.round(((packed.gap * 0.45) / baseRadius(dot)) * 100) / 100;
  const count = (group: Group): number => dots.filter((dot) => groupOf(dot) === group).length;
  const aipac = dots.filter((dot) => groupOf(dot) === 'aipac');
  const byParty = (party: string): number => aipac.filter((dot) => dot.seat.party === party).length;
  const clustered = (): Point[] => packed.points;
  return [
    {
      caption: 'Money doesn\'t sit by party. Next, this step will group members who share the same top funders, ' +
        'so Democrats and Republicans can land side by side. That grouping needs every member\'s donors, ' +
        'which come in a later part of this preview.',
      layout: seated,
      shade: partyShade,
      placeholder: true,
    },
    {
      caption: `Some funders have names you can follow. ${seats(count('aipac'))} took money from AIPAC's PAC ` +
        `(${number(byParty('Democrat'))} Democratic, ${number(byParty('Republican'))} Republican). ` +
        `${seats(count('corporate'))} more took money from PACs a corporation sponsors, and ` +
        `${number(count('other'))} took neither. This counts the PACs' own gifts; ` +
        'gifts people send through AIPAC aren\'t counted here yet.',
      blocSheets: true,
      layout: clustered,
      shade: partyShade,
      size: clusterSize,
      labels: packed.labels,
      figure: [`AIPAC's PAC ${money(blocCents(dots, 'aipac'))}`, `Corporate PACs ${money(blocCents(dots, 'corporate_pac'))}`],
    },
    {
      caption: voted
        ? 'Then watch them vote: step through bills a funder lobbied on and see each group split into yes and no, ' +
          'often across party lines.'
        : 'Then watch them vote: swipe through bills and see each group split into yes and no, often across ' +
          'party lines. This step fills in once the bills are published.',
      layout: clustered,
      shade: partyShade,
      size: clusterSize,
      labels: packed.labels,
      carousel: voted,
      placeholder: !voted,
    },
    {
      caption: 'Now seat them by who funds them: the same chambers, in groups instead of parties. The boldest ' +
        'dots took money from AIPAC\'s PAC, grey ones from corporate PACs, white ones other money. ' +
        'Faint outlines have nothing filed yet.',
      layout: wedges,
      shade: groupShade,
    },
    {
      caption: 'Does my politician deserve another term? Rate a few real bills, then see how your member voted.',
      layout: seated,
      shade: partyShade,
      link: { href: '/receipts/app/verdict', label: 'Find out ›' },
    },
  ];
}

export function storySteps(dots: Dot[], voted = false): Step[] {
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
    ...(dots.some((dot) => raised(dot) !== null) ? [...moneySteps(dots), ...blocSteps(dots, voted)] : []),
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
    `aria-label="Every seat in Congress, one dot each">${circles.join('')}` +
    `<g id="story-labels">${renderLabels(step)}</g></svg>`;
}

function renderLabels(step: Step): string {
  return (step.labels ?? []).map((label) => `<text x="${label.x}" y="${label.y}">${escapeHtml(label.text)}</text>`).join('');
}

function renderLink(step: Step): string {
  return step.link ? `<br><a class="lnk" href="${escapeHtml(step.link.href)}">${escapeHtml(step.link.label)}</a>` : '';
}

export function renderSteps(steps: Step[], total: number): string {
  return steps.map((step, i) =>
    `<section class="step" data-step="${i}"><div class="cap${step.placeholder ? ' placeholder' : ''}">` +
      `<div class="stepno">Step ${i + 1} of ${total}${step.placeholder ? ' · coming soon' : ''}</div>` +
      `${withTerms(escapeHtml(step.caption))}${step.blocSheets ? renderBlocButtons() : ''}${renderLink(step)}${step.carousel ? '<div class="carousel" id="story-carousel"></div>' : ''}</div></section>`,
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
  svg.classList.toggle('dim', step.placeholder === true);
  const labels = svg.querySelector('#story-labels');
  if (labels) labels.innerHTML = renderLabels(step);
}
