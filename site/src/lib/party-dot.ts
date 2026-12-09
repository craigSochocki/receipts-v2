// The prototype's party badge: a small round dot with D, R or I beside a member's name, in the party's color.
// FEC files a party as a code (DEM) and the story file as a word (Democrat); both read here. A party outside the three
// shows no dot, so a dot never claims a party the filing does not give.

import { escapeHtml } from './member-receipt';

const PARTIES: Record<string, { letter: string; name: string }> = {
  DEM: { letter: 'D', name: 'Democrat' },
  Democrat: { letter: 'D', name: 'Democrat' },
  REP: { letter: 'R', name: 'Republican' },
  Republican: { letter: 'R', name: 'Republican' },
  IND: { letter: 'I', name: 'Independent' },
  Independent: { letter: 'I', name: 'Independent' },
};

export function partyDot(party: string | null): string {
  const known = party === null ? undefined : PARTIES[party];
  return known === undefined
    ? ''
    : `<span class="pd pd-${known.letter}" title="${escapeHtml(known.name)}" role="img" aria-label="${escapeHtml(known.name)}">${known.letter}</span>`;
}
