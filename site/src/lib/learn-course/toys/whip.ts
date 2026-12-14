// Whip the votes (steps 16, 19): your party has 9, you need 6. Four are sure, three waver, two never move.
// A favor wins a member who wants one; pressure wins one who bends and angers one who doesn't.

export interface PartyMember {
  kind: 'yes' | 'wavering' | 'no';
  favor?: boolean;
  pressure?: boolean;
  says?: string;
}

export const PARTY: PartyMember[] = [
  { kind: 'yes' }, { kind: 'yes' }, { kind: 'yes' }, { kind: 'yes' },
  { kind: 'wavering', favor: true, pressure: true, says: 'My district wants a new road. Help me there and I am in.' },
  { kind: 'wavering', favor: true, pressure: false, says: 'Push me and I dig in. A favor for my town would do it.' },
  { kind: 'wavering', favor: false, pressure: true, says: 'I like my committee seat. I would hate to lose it.' },
  { kind: 'no', says: 'My district hates this. Nothing will move me.' },
  { kind: 'no', says: 'I promised to vote no. I keep my word.' },
];
export const NEED = 6;

export interface WhipState {
  selected: number | null;
  won: number[];
  favors: number;
  angry: number;
  passed: boolean | null;
  guess: number | null;
}

export const START: WhipState = { selected: null, won: [], favors: 2, angry: 0, passed: null, guess: null };

export const isYes = (s: WhipState, i: number) => PARTY[i].kind === 'yes' || s.won.includes(i);
export const yesCount = (s: WhipState) => PARTY.filter((_, i) => isYes(s, i)).length;

const win = (s: WhipState, i: number) => (s.won.includes(i) ? s.won : [...s.won, i]);

export function offerFavor(s: WhipState): WhipState {
  const i = s.selected;
  if (i === null || s.favors < 1) return s;
  return { ...s, favors: s.favors - 1, won: PARTY[i].favor ? win(s, i) : s.won };
}

export function applyPressure(s: WhipState): WhipState {
  const i = s.selected;
  if (i === null) return s;
  return PARTY[i].pressure ? { ...s, won: win(s, i) } : { ...s, angry: s.angry + 1 };
}

export const holdVote = (s: WhipState): WhipState => ({ ...s, passed: yesCount(s) >= NEED });

export const CHECK_OPTIONS = ['Members who are sure', 'A few wavering members', 'The other party'];
export const CHECK_ANSWER = 1;
