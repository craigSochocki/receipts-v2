// Be the Speaker (chapter one, level 1): only 3 bills get a vote this week. Skip the bills your own
// party wants and you lose the job. The pile and the party are teaching fiction.

// Each bill lists which of your 9 party members want it.
export const PILE = [
  { id: 'mine', name: 'Your bill', wantedBy: [0] },
  { id: 'farm', name: 'Farm aid', wantedBy: [1, 2] },
  { id: 'tax', name: 'Tax cut', wantedBy: [3, 4, 5] },
  { id: 'bord', name: 'Border funding', wantedBy: [6, 7] },
  { id: 'post', name: 'Post office name', wantedBy: [] },
  { id: 'hwy', name: 'Highway repairs', wantedBy: [8, 2] },
];
export const SLOTS = 3;
const UPSET_LIMIT = 5;

export const CHECK_OPTIONS = ['Yes, it can', 'No, it gets a vote'];
export const CHECK_ANSWER = 0;

export interface SpeakerState {
  scheduled: string[];
  kept: boolean | null;
  guess: number | null;
}

export const START: SpeakerState = { scheduled: [], kept: null, guess: null };

export function pleased(s: SpeakerState): Set<number> {
  return new Set(PILE.filter((bill) => s.scheduled.includes(bill.id)).flatMap((bill) => bill.wantedBy));
}

export const upset = (s: SpeakerState) => 9 - pleased(s).size;

// Tapping a bill gives it a slot or takes the slot back; a fourth bill is ignored.
export function toggle(s: SpeakerState, id: string): SpeakerState {
  if (s.kept) return s;
  const on = s.scheduled.includes(id);
  if (!on && s.scheduled.length >= SLOTS) return s;
  return { ...s, kept: null, scheduled: on ? s.scheduled.filter((x) => x !== id) : [...s.scheduled, id] };
}

export function runWeek(s: SpeakerState): SpeakerState {
  return s.scheduled.length < SLOTS ? s : { ...s, kept: upset(s) < UPSET_LIMIT };
}

export const retryWeek = (s: SpeakerState): SpeakerState => ({ ...s, scheduled: [], kept: null });
