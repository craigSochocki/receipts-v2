// The ChamberDots visual (Learn design plan, section 10a): one dot per member in the story's hemicycle
// layout and party colors. Before the guess every dot is a grey outline and the tally reads ? - ?;
// the reveal fills yea dots solid in their party color and nay dots hollow, and draws the threshold
// spoke. Pure logic here; the component renders it.

import { seatPoints, type SeatPoint } from './congress';

// The legend line that teaches the dot encoding, carried by the first chart on a page. One
// source: the component prints it, and the Floor course's pinned pair panel prints it under the
// pair (the pair's halves have no room for it) — the words must not drift apart.
export const DOTS_LEGEND = 'Each dot is one member. Filled and hollow show the two sides; color is party; the line marks the number needed. Dots fill in once you guess.';

export type VoteValue = 'yea' | 'nay' | 'present' | 'not-voting';
export type Threshold = 'majority' | 'two-thirds' | 'sixty' | null;
export type DotsState = 'hidden' | 'revealed';

export interface MemberVote {
  name: string;
  party: string; // 'Democrat', 'Republican', anything else renders as independent grey
  vote: VoteValue;
  href?: string;
}

export interface Tally {
  yea: number;
  nay: number;
  present: number;
  notVoting: number;
  voting: number; // yea + nay + present: the base for majority and two-thirds
}

export function tallyOf(votes: MemberVote[]): Tally {
  const tally: Tally = { yea: 0, nay: 0, present: 0, notVoting: 0, voting: 0 };
  for (const vote of votes) {
    if (vote.vote === 'yea') tally.yea += 1;
    else if (vote.vote === 'nay') tally.nay += 1;
    else if (vote.vote === 'present') tally.present += 1;
    else tally.notVoting += 1;
  }
  tally.voting = tally.yea + tally.nay + tally.present;
  return tally;
}

// How many yea votes the threshold demands, given the tally.
export function thresholdCount(threshold: Threshold, tally: Tally): number | null {
  if (threshold === 'majority') return Math.floor(tally.voting / 2) + 1;
  if (threshold === 'two-thirds') return Math.ceil((2 * tally.voting) / 3);
  if (threshold === 'sixty') return 60;
  return null;
}

export function thresholdLabel(threshold: Threshold, tally: Tally): string {
  const count = thresholdCount(threshold, tally);
  if (threshold === 'sixty') return '60 to end debate';
  if (threshold === 'two-thirds') return `${count} for two-thirds`;
  if (threshold === 'majority') return `${count} for a majority`;
  return '';
}

// Dots are laid out yea first, then nay, present, not voting, so the threshold line splits the arc.
const VOTE_ORDER: Record<VoteValue, number> = { yea: 0, nay: 1, present: 2, 'not-voting': 3 };

export function sortedVotes(votes: MemberVote[]): MemberVote[] {
  return [...votes].sort((a, b) => VOTE_ORDER[a.vote] - VOTE_ORDER[b.vote] || a.name.localeCompare(b.name));
}

// The story's classes: filled party color for yea, hollow for nay, grey for the rest; hidden is all grey.
export function dotClass(vote: MemberVote, state: DotsState): string {
  if (state === 'hidden') return 'dot-grey';
  const party = vote.party === 'Democrat' ? 'seat-dem' : vote.party === 'Republican' ? 'seat-rep' : 'seat-other';
  if (vote.vote === 'yea') return party;
  if (vote.vote === 'nay') return `${party} hollow`;
  if (vote.vote === 'present') return 'seat-other';
  return 'seat-empty';
}

export interface PlacedDot {
  vote: MemberVote;
  point: SeatPoint;
  className: string;
}

// How many arc rows a chamber of this size draws in: the House's deep arc, the Senate's shallow one.
function rowsFor(total: number): number {
  return total > 100 ? 12 : 5;
}

export function placeDots(votes: MemberVote[], state: DotsState): PlacedDot[] {
  const sorted = sortedVotes(votes);
  const points = seatPoints(sorted.length, rowsFor(sorted.length));
  return sorted.map((vote, i) => ({ vote, point: points[i] as SeatPoint, className: dotClass(vote, state) }));
}

export interface ThresholdSpoke {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  labelX: number;
  labelY: number;
}

// The arc's center in the 200-wide box: seatPoints spreads the seats around (100, 100), the
// bottom middle, at radii from 38 (the innermost row) to 95 (the outermost).
const ARC_CENTER = { x: 100, y: 100 };
const SPOKE_INNER = 30; // starts in the bowl, just inside the innermost row of dots
const SPOKE_OUTER = 98; // ends just past the outermost row

// The threshold mark, drawn honestly: the dots sit on an arc, so a vertical line at
// count/total across the box does not fall where the count is reached. Instead the mark is a
// radial spoke at the angle of the seat where the count is reached — halfway between the last
// seat the threshold needs and the next seat — running from the bowl out through the arc. The
// label sits in the bowl, on the spoke's line, where no dots are.
export function thresholdSpoke(threshold: Threshold, tally: Tally, total: number): ThresholdSpoke | null {
  const count = thresholdCount(threshold, tally);
  if (count === null || total === 0) return null;
  const points = seatPoints(total, rowsFor(total));
  const direction = (point: SeatPoint): { x: number; y: number } => {
    const dx = point.x - ARC_CENTER.x;
    const dy = point.y - ARC_CENTER.y;
    const length = Math.hypot(dx, dy) || 1;
    return { x: dx / length, y: dy / length };
  };
  let dir: { x: number; y: number };
  if (count >= total) {
    dir = direction(points[total - 1] as SeatPoint);
  } else if (count <= 0) {
    dir = direction(points[0] as SeatPoint);
  } else {
    const before = direction(points[count - 1] as SeatPoint);
    const after = direction(points[count] as SeatPoint);
    const mx = before.x + after.x;
    const my = before.y + after.y;
    const length = Math.hypot(mx, my);
    dir = length < 1e-6 ? before : { x: mx / length, y: my / length };
  }
  const at = (radius: number): { x: number; y: number } => ({
    x: Math.round((ARC_CENTER.x + dir.x * radius) * 10) / 10,
    y: Math.round((ARC_CENTER.y + dir.y * radius) * 10) / 10,
  });
  const inner = at(SPOKE_INNER);
  const outer = at(SPOKE_OUTER);
  const label = at(19);
  return { x1: inner.x, y1: inner.y, x2: outer.x, y2: outer.y, labelX: label.x, labelY: label.y };
}

export function tallyText(tally: Tally, state: DotsState, outcome?: string): string {
  if (state === 'hidden') return '? - ?';
  const base = `${tally.yea}-${tally.nay}`;
  return outcome === undefined ? base : `${outcome} ${base}`;
}

export interface PartySplit {
  party: string;
  yea: number;
  nay: number;
  present: number;
  notVoting: number;
}

const PARTY_ORDER = ['Democrat', 'Republican'];
const PARTY_PLURALS: Record<string, string> = { Democrat: 'Democrats', Republican: 'Republicans', Independent: 'Independents' };

// How each party's members voted, Democrats first, then Republicans, then any other party by name.
export function partySplit(votes: MemberVote[]): PartySplit[] {
  const byParty = new Map<string, PartySplit>();
  for (const vote of votes) {
    let split = byParty.get(vote.party);
    if (split === undefined) {
      split = { party: vote.party, yea: 0, nay: 0, present: 0, notVoting: 0 };
      byParty.set(vote.party, split);
    }
    if (vote.vote === 'yea') split.yea += 1;
    else if (vote.vote === 'nay') split.nay += 1;
    else if (vote.vote === 'present') split.present += 1;
    else split.notVoting += 1;
  }
  const rank = (party: string): number => {
    const index = PARTY_ORDER.indexOf(party);
    return index === -1 ? PARTY_ORDER.length : index;
  };
  return [...byParty.values()].sort((a, b) => rank(a.party) - rank(b.party) || a.party.localeCompare(b.party));
}

export interface ChartSummaryInput {
  chamber: 'house' | 'senate';
  label?: string; // the motion or question the chart shows
  date?: string; // skipped when the label already carries it
  votes: MemberVote[];
  threshold?: Threshold;
  outcome?: string; // 'PASSED', 'FAILED', 'REJECTED'
}

// The chart's full text alternative (the skill's accessibility reference: claim, scope, unit,
// caveat, in sentences). Before the reveal it names the chamber, the motion, and the date and
// says the result is hidden — it must not spoil the outcome the reader is about to guess, any
// more than the grey dots do. After the reveal it adds the outcome, the tally, the party split
// (computed from the same votes the dots draw), and the threshold.
export function chartSummary(input: ChartSummaryInput, state: DotsState): string {
  const chamberName = input.chamber === 'house' ? 'House' : 'Senate';
  const datePart =
    input.date !== undefined && input.label !== undefined && !input.label.includes(input.date) ? `, ${input.date}` : '';
  const head = input.label === undefined ? `${chamberName}.` : `${chamberName}. ${input.label}${datePart}.`;
  if (state === 'hidden') return `${head} The result is hidden until you guess.`;
  const tally = tallyOf(input.votes);
  const sentences = [head];
  sentences.push(
    input.outcome === undefined
      ? `The vote was ${tally.yea} to ${tally.nay}.`
      : `${input.outcome.charAt(0)}${input.outcome.slice(1).toLowerCase()} ${tally.yea} to ${tally.nay}.`,
  );
  for (const split of partySplit(input.votes)) {
    const name = PARTY_PLURALS[split.party] ?? `${split.party} members`;
    let line = `${name} voted ${split.yea} yes, ${split.nay} no`;
    if (split.present > 0) line += `, ${split.present} present`;
    if (split.notVoting > 0) line += `, ${split.notVoting} not voting`;
    sentences.push(`${line}.`);
  }
  if (input.threshold !== null && input.threshold !== undefined) {
    sentences.push(`The threshold was ${thresholdLabel(input.threshold, tally)}.`);
  }
  return sentences.join(' ');
}

// The pause between staggered reveals after a guess. Under prefers-reduced-motion the reveals
// still happen — the evidence is the point — but all at once: the skill's rule is that the reduced
// version shows the same final state, just without the motion (Dec 9, 2026 skill pass).
export function revealStepMs(): number {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return 700;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 700;
}

// Reveal a rendered ChamberDots figure in place (the guess was answered): fill each dot by its vote,
// show the threshold spoke, and swap the tally to the outcome. The component renders every dot with
// data-vote and data-party, and the threshold group as data-threshold-group, so this stays a thin
// class swap — the same classes the server render would have produced.
export function revealDots(figure: HTMLElement): void {
  figure.dataset.state = 'revealed';
  const votes: MemberVote[] = [];
  for (const circle of figure.querySelectorAll<SVGCircleElement>('circle[data-vote]')) {
    const vote: MemberVote = {
      name: circle.dataset.name ?? '',
      party: circle.dataset.party ?? '',
      vote: (circle.dataset.vote ?? 'not-voting') as VoteValue,
    };
    votes.push(vote);
    circle.setAttribute('class', dotClass(vote, 'revealed'));
  }
  const group = figure.querySelector<SVGGElement>('[data-threshold-group]');
  if (group !== null) group.style.removeProperty('display');
  const caption = figure.querySelector<HTMLElement>('[data-tally]');
  const text = tallyText(tallyOf(votes), 'revealed', caption?.dataset.outcome);
  if (caption !== null) caption.textContent = text;
  // The figure's accessible name gains the outcome, matching what the tally now shows; the tally
  // is a live region, so the change announces itself to screen readers.
  const svg = figure.querySelector('svg');
  if (svg !== null && svg.dataset.ariaBase !== undefined) {
    svg.setAttribute('aria-label', `${svg.dataset.ariaBase}: ${text}`);
  }
  // The full text alternative swaps from its spoiler-free version to the complete summary the
  // component rendered into data-desc-revealed.
  const desc = figure.querySelector<HTMLElement>('[data-chart-desc]');
  if (desc !== null && desc.dataset.descRevealed !== undefined) {
    desc.textContent = desc.dataset.descRevealed;
  }
}
