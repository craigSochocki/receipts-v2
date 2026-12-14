// Be the Speaker (steps 10-12, 15): three slots, six made-up bills. Each party member whose bill gets no
// slot is upset; 5 or more upset and you lose the job.

export interface PileBill {
  id: string;
  name: string;
  backers: number[];
}

export const PILE: PileBill[] = [
  { id: 'mine', name: 'Your bill', backers: [0] },
  { id: 'farm', name: 'Farm aid', backers: [1, 2] },
  { id: 'tax', name: 'Tax cut', backers: [3, 4, 5] },
  { id: 'bord', name: 'Border funding', backers: [6, 7] },
  { id: 'post', name: 'Post office name', backers: [] },
  { id: 'hwy', name: 'Highway repairs', backers: [8, 2] },
];
export const SLOTS = 3;
export const LOSE_AT = 5;

export interface SpeakerState {
  picked: string[];
  kept: boolean | null;
  guess: number | null;
}

export const START: SpeakerState = { picked: [], kept: null, guess: null };

export function pleased(s: SpeakerState): Set<number> {
  return new Set(PILE.filter((b) => s.picked.includes(b.id)).flatMap((b) => b.backers));
}

export const upset = (s: SpeakerState) => 9 - pleased(s).size;

export function toggle(s: SpeakerState, id: string): SpeakerState {
  if (s.kept) return s;
  if (s.picked.includes(id)) return { ...s, picked: s.picked.filter((x) => x !== id), kept: null };
  if (s.picked.length >= SLOTS) return s;
  return { ...s, picked: [...s.picked, id], kept: null };
}

export function runWeek(s: SpeakerState): SpeakerState {
  return s.picked.length < SLOTS ? s : { ...s, kept: upset(s) < LOSE_AT };
}

export const CHECK_OPTIONS = ['Yes, it can', 'No, it gets a vote'];
export const CHECK_ANSWER = 0;
