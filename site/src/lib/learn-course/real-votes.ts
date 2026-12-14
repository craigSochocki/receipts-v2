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
