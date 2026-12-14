// Real moments from the published roll calls (votes.json). Every figure here is the Clerk's or the
// Senate's own tally; nothing is estimated. "Broke ranks" means voting on the other side from most of
// one's own party, on a vote where the two parties' majorities were on opposite sides.
import type { PartyTally, RollCallLine } from '../screens.generated';

export interface Crossing {
  party: string;
  crossed: number;
}

export interface BrokenRanks {
  vote: RollCallLine;
  crossings: Crossing[];
}

const side = (t: PartyTally) => (t.yea > t.nay ? 'yea' : t.nay > t.yea ? 'nay' : null);

export function crossings(vote: RollCallLine): Crossing[] | null {
  const main = vote.by_party.filter((t) => t.party === 'D' || t.party === 'R');
  const sides = main.map(side);
  if (main.length !== 2 || sides.includes(null) || sides[0] === sides[1]) return null;
  const crossed = main.map((t) => ({ party: t.party, crossed: Math.min(t.yea, t.nay) })).filter((c) => c.crossed > 0);
  return crossed.length ? crossed : null;
}

// The closest party-split vote where someone broke ranks; on a tie, the newest.
export function closestBrokenRanks(votes: RollCallLine[]): BrokenRanks | null {
  let best: BrokenRanks | null = null;
  for (const vote of votes) {
    if (vote.yea === null || vote.nay === null) continue;
    const crossed = crossings(vote);
    if (!crossed) continue;
    const margin = Math.abs(vote.yea - vote.nay);
    const bestMargin = best ? Math.abs(best.vote.yea! - best.vote.nay!) : Infinity;
    if (margin < bestMargin || (margin === bestMargin && best && vote.vote_date > best.vote.vote_date)) best = { vote, crossings: crossed };
  }
  return best;
}

const PARTY_NAMES: Record<string, string> = { D: 'Democrats', R: 'Republicans' };

export function crossingLine(c: Crossing): string {
  return `${c.crossed} ${c.crossed === 1 ? PARTY_NAMES[c.party].slice(0, -1) : PARTY_NAMES[c.party]} voted against most of their party`;
}

export interface PartyLoyalty {
  party: string;
  withParty: number;
  cast: number;
}

// Of each main party's yea and nay votes, how many went the way most of that party went, across every
// published roll call. Ties within a party count no one as with it. Present and not voting are left out.
export function partyLoyalty(votes: RollCallLine[]): PartyLoyalty[] {
  const totals = new Map<string, PartyLoyalty>();
  for (const vote of votes) {
    for (const t of vote.by_party) {
      if (t.party !== 'D' && t.party !== 'R') continue;
      const line = totals.get(t.party) ?? { party: t.party, withParty: 0, cast: 0 };
      line.cast += t.yea + t.nay;
      if (t.yea !== t.nay) line.withParty += Math.max(t.yea, t.nay);
      totals.set(t.party, line);
    }
  }
  return ['D', 'R'].flatMap((p) => (totals.has(p) && totals.get(p)!.cast > 0 ? [totals.get(p)!] : []));
}

export const loyaltyPercent = (l: PartyLoyalty) => Math.floor((100 * l.withParty) / l.cast);

export function loyaltyLine(lines: PartyLoyalty[], rollCount: number): string {
  const parts = lines.map((l) => `${PARTY_NAMES[l.party]} ${loyaltyPercent(l)}%`);
  return `In the ${rollCount} roll calls in the latest published record, the share of yea and nay votes that went with most of the member's own party: ${parts.join(', ')}.`;
}

// Floor motions as the Clerk and the Senate word them in a roll call's question.
export const MOTIONS = {
  cloture: /cloture/i,
  suspension: /suspend the rules/i,
  table: /\btable\b/i,
  recommit: /recommit/i,
} as const;

export type Motion = keyof typeof MOTIONS;

export function newestMotion(votes: RollCallLine[], motion: Motion): RollCallLine | null {
  return votes
    .filter((v) => MOTIONS[motion].test(v.question))
    .reduce<RollCallLine | null>((best, v) => (!best || v.vote_date > best.vote_date || (v.vote_date === best.vote_date && v.roll_number > best.roll_number) ? v : best), null);
}
