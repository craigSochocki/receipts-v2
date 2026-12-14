// The published roll calls, fetched once per page however many /learn islands read them.
import { loadScreen } from '../data';
import type { RollCallLine, VotesScreen } from '../screens.generated';

let votes: Promise<RollCallLine[]> | null = null;

export function loadVotes(): Promise<RollCallLine[]> {
  votes ??= loadScreen<VotesScreen>('votes.json').then(({ screen }) => screen.roll_calls);
  return votes;
}
