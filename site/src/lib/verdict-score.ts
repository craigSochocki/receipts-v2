// The verdict's math (VERDICT.md, rules/rrl): the votes score from the visitor's ratings, the blend with funding, and
// the stamp. The numbers come from verdict-spec.generated.json, compiled from rules/rrl; none is written here. It runs
// in the browser, and nothing about the visitor leaves it.

import spec from './verdict-spec.generated.json';

export type MoneyStop = 'not_at_all' | 'a_little' | 'a_lot' | 'decisive';
export type Issue = 'health' | 'guns' | 'immigration' | 'economy' | 'democracy';
export type IssueDials = Record<Issue, number>;

// One rated bill the member took a side on. weight is 1 for a final vote and the published tier for a procedural one.
export interface ScoredVote {
  procedural: boolean;
  weight: number;
  match: boolean;
  issue: Issue | null;
}

// passage and procedural are the two lines as shown, each 0 to 100. proceduralShare is how much of the votes score
// the procedural line decided, 0 to 1.
export interface VotesScore {
  score: number | null;
  passage: number | null;
  procedural: number | null;
  proceduralShare: number;
}

// moved: the procedural votes changed the stamp. limited: the one-level limit held it back.
export interface VerdictResult {
  score: number | null;
  stamp: string | null;
  votes: VotesScore;
  moneyWeight: number;
  moved: boolean;
  limited: boolean;
}

function limit(name: string): number {
  const found = spec.limits.find((item) => item.name === name);
  if (found === undefined) throw new Error(`verdict spec has no ${name}`);
  return found.at_most;
}

const PROCEDURAL_SHARE = limit('procedural_share');
const STAMP_LEVELS = limit('procedural_stamp_effect');

export function moneyWeight(stop: MoneyStop): number {
  const stops = spec.inputs.find((input) => input.name === 'money')?.stops as { stop: string; weight: number }[];
  const found = stops.find((item) => item.stop === stop);
  if (found === undefined) throw new Error(`verdict spec has no money stop ${stop}`);
  return found.weight / 100;
}

// One decimal, half up, the way a published score is rounded.
function rounded(score: number): number {
  return Math.floor(score * 10 + 0.5 + 1e-9) / 10;
}

// A bill in one of the five clusters counts 1 + its dial; any other bill counts 1.
function line(votes: ScoredVote[], dials: IssueDials): { score: number; weight: number } | null {
  let won = 0;
  let weight = 0;
  for (const vote of votes) {
    const counts = vote.weight * (vote.issue === null ? 1 : 1 + dials[vote.issue]);
    weight += counts;
    if (vote.match) won += counts;
  }
  return weight === 0 ? null : { score: (100 * won) / weight, weight };
}

// Procedural votes keep their own weight up to the cap, a quarter of the votes score. With no final vote beside them
// there is nothing to cap, and they are the whole score (Craig, Dec 22, 2026).
export function votesScore(votes: ScoredVote[], dials: IssueDials): VotesScore {
  const passage = line(votes.filter((vote) => !vote.procedural), dials);
  const procedural = line(votes.filter((vote) => vote.procedural), dials);
  let share = 0;
  if (procedural !== null) {
    share = passage === null ? 1 : Math.min(PROCEDURAL_SHARE, procedural.weight / (passage.weight + procedural.weight));
  }
  return {
    score: passage === null && procedural === null
      ? null
      : rounded((passage?.score ?? 0) * (1 - share) + (procedural?.score ?? 0) * share),
    passage: passage === null ? null : rounded(passage.score),
    procedural: procedural === null ? null : rounded(procedural.score),
    proceduralShare: share,
  };
}

// A factor with no score drops out and the other carries the verdict. Money set to "Not at all" never carries it.
export function blend(votes: number | null, funding: number | null, weight: number): number | null {
  if (votes === null) return funding === null || weight === 0 ? null : funding;
  return funding === null ? votes : rounded(votes * (1 - weight) + funding * weight);
}

type Stamp = { label: string; above?: number; below?: number; between?: number[] };

// The stamps run best to worst in the spec, so a stamp's place in the list is its level.
function levelOf(score: number): number {
  return (spec.stamps as Stamp[]).findIndex((stamp) =>
    stamp.above !== undefined ? score > stamp.above
      : stamp.below !== undefined ? score < stamp.below
        : score >= (stamp.between as number[])[0] && score <= (stamp.between as number[])[1]);
}

export function verdict(votes: ScoredVote[], funding: number | null, money: MoneyStop, dials: IssueDials): VerdictResult {
  const weight = moneyWeight(money);
  const full = votesScore(votes, dials);
  const score = blend(full.score, funding, weight);
  const without = blend(votesScore(votes.filter((vote) => !vote.procedural), dials).score, funding, weight);
  if (score === null) return { score, stamp: null, votes: full, moneyWeight: weight, moved: false, limited: false };
  const reached = levelOf(score);
  const before = without === null ? reached : levelOf(without);
  const level = Math.max(before - STAMP_LEVELS, Math.min(before + STAMP_LEVELS, reached));
  return {
    score, stamp: spec.stamps[level].label, votes: full, moneyWeight: weight,
    moved: level !== before, limited: level !== reached,
  };
}
