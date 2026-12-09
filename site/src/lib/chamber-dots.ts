// The ChamberDots visual (Learn design plan, section 10a): one dot per member in the story's hemicycle
// layout and party colors. Before the guess every dot is a grey outline and the tally reads ? - ?;
// the reveal fills yea dots solid in their party color and nay dots hollow, and draws the threshold
// line. Pure logic here; the component renders it.

import { seatPoints, type SeatPoint } from './congress';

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

export function placeDots(votes: MemberVote[], state: DotsState): PlacedDot[] {
  const sorted = sortedVotes(votes);
  const rows = sorted.length > 100 ? 12 : 5;
  const points = seatPoints(sorted.length, rows);
  return sorted.map((vote, i) => ({ vote, point: points[i] as SeatPoint, className: dotClass(vote, state) }));
}

// Where the threshold line falls across the 200-wide arc box: at the yea count the threshold needs.
export function thresholdX(threshold: Threshold, tally: Tally, total: number): number | null {
  const count = thresholdCount(threshold, tally);
  if (count === null || total === 0) return null;
  return Math.round((count / total) * 200 * 10) / 10;
}

export function tallyText(tally: Tally, state: DotsState, outcome?: string): string {
  if (state === 'hidden') return '? - ?';
  const base = `${tally.yea}-${tally.nay}`;
  return outcome === undefined ? base : `${outcome} ${base}`;
}

// The pause between staggered reveals after a guess. Under prefers-reduced-motion the reveals
// still happen — the evidence is the point — but all at once: the skill's rule is that the reduced
// version shows the same final state, just without the motion (Dec 9, 2026 skill pass).
export function revealStepMs(): number {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return 700;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 700;
}

// Reveal a rendered ChamberDots figure in place (the guess was answered): fill each dot by its vote,
// show the threshold line, and swap the tally to the outcome. The component renders every dot with
// data-vote and data-party, and the threshold group with data-threshold-x, so this stays a thin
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
}
