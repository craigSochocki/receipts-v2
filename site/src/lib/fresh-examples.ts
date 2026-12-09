// Fresh examples (the design plan's section 8): a level's closing block shows the newest record in
// the nightly data that matches the level's pattern — for 07H, the newest motion to recommit. The
// matcher reads the existing votes screen file; no new queries, no pipeline change (the file already
// carries the question text). No match in current data means no block, never a placeholder.

import type { RollCallLine, VotesScreen } from './screens.generated';

export interface FreshMatcher {
  chamber: 'H' | 'S';
  questionPrefix: string;
}

// The levels that declare a fresh ending, by level-page slug.
export const FRESH_MATCHERS: Record<string, FreshMatcher> = {
  '04': { chamber: 'H', questionPrefix: 'On Passage' },
  '06h': { chamber: 'H', questionPrefix: 'On Ordering the Previous Question' },
  '07h': { chamber: 'H', questionPrefix: 'On Motion to Recommit' },
  '07s': { chamber: 'S', questionPrefix: 'On the Cloture Motion' },
};

export function newestMatch(screen: VotesScreen, matcher: FreshMatcher): RollCallLine | null {
  const matches = screen.roll_calls.filter(
    (roll) => roll.chamber === matcher.chamber && roll.question.startsWith(matcher.questionPrefix),
  );
  if (matches.length === 0) return null;
  return matches.reduce((a, b) => (b.vote_date > a.vote_date || (b.vote_date === a.vote_date && b.roll_number > a.roll_number) ? b : a));
}

export function freshLine(roll: RollCallLine): string {
  const tally = roll.yea !== null && roll.nay !== null ? `, ${roll.yea}-${roll.nay}` : '';
  const what = roll.legis_num !== null ? `${roll.legis_num}: ` : '';
  return `${what}${roll.question} — ${roll.vote_date}${roll.result !== null ? `, ${roll.result}` : ''}${tally}`;
}
