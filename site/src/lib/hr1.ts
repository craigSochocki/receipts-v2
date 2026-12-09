// The hand-picked teaching record's member votes (the design plan's sections 5 and 10a): H.R. 1's
// five roll calls, taken from the House Clerk and Senate roll call files and stored as data
// (site/src/data/hr1-votes.json) so the ChamberDots visuals draw the real vote, member by member.

import data from '../data/hr1-votes.json';
import type { MemberVote } from './chamber-dots';

export type Hr1VoteKey = 'prev-question' | 'rule' | 'recommit' | 'house-passage' | 'senate-passage' | 'cloture-hr5371';

interface Hr1VoteSet {
  chamber: 'house' | 'senate';
  question: string;
  date: string;
  votes: MemberVote[];
}

const sets = (data as { votes: Record<string, Hr1VoteSet> }).votes;

export function hr1Votes(key: Hr1VoteKey): Hr1VoteSet {
  const set = sets[key];
  if (set === undefined) throw new Error(`unknown H.R. 1 vote set: ${key}`);
  return set;
}
