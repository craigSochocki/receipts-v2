// Push a bill (chapter one, level 1): pick a made-up idea, win the committee (2 of 3), then the room
// (5 of 9), then guess what happens to most real bills. The bills and members are teaching fiction.

export interface Idea {
  id: string;
  name: string;
  line: string;
  change: string;
}

export const IDEAS: Idea[] = [
  { id: 'pot', name: 'Fix potholes faster', line: 'Roads get repaired within 30 days of a report.', change: 'Pay for it from the existing road budget, not a new fee' },
  { id: 'lib', name: 'Library cards for every kid', line: 'Every child gets a free library card at school.', change: 'Let each town opt out' },
  { id: 'dst', name: 'Keep daylight saving all year', line: 'Clocks stop changing twice a year.', change: 'Start it in two years, not next spring' },
];

export type Room = 'c' | 'r';

// How each member votes on the bill as written (base) and with the change (chg): 1 yes, 0 no.
interface Member { base: 0 | 1; chg: 0 | 1 }
export const MEMBERS: Record<Room, Member[]> = {
  c: [{ base: 1, chg: 1 }, { base: 0, chg: 1 }, { base: 0, chg: 0 }],
  r: [{ base: 1, chg: 1 }, { base: 1, chg: 1 }, { base: 1, chg: 0 }, { base: 1, chg: 1 }, { base: 0, chg: 1 }, { base: 0, chg: 1 }, { base: 0, chg: 0 }, { base: 0, chg: 0 }, { base: 0, chg: 1 }],
};
export const NEED: Record<Room, number> = { c: 2, r: 5 };
export const ROOM_STEP: Record<Room, number> = { c: 3, r: 4 };

const YES = ['My district wants this.', 'It is cheap and popular back home.', 'My party leaders back it.', 'Local groups asked me to vote yes.'];
const NO = ['My district thinks it costs too much.', 'My party leaders are against it.', 'I want more changes first.', 'Groups back home oppose it.'];

export const CHECK_OPTIONS = ['Most become law', 'About half become law', 'Most die in committee'];
export const CHECK_ANSWER = 2;

export interface BillState {
  id: string | null;
  name: string | null;
  asked: Record<Room, number[]>;
  changed: Record<Room, boolean>;
  result: Record<Room, 'passed' | 'failed' | null>;
  heard: Record<Room, number | null>;
  guess: number | null;
}

export const START: BillState = {
  id: null,
  name: null,
  asked: { c: [], r: [] },
  changed: { c: false, r: false },
  result: { c: null, r: null },
  heard: { c: null, r: null },
  guess: null,
};

export const voteOf = (s: BillState, k: Room, i: number) => (s.changed[k] ? MEMBERS[k][i].chg : MEMBERS[k][i].base);
export const yesCount = (s: BillState, k: Room) => MEMBERS[k].filter((_, i) => voteOf(s, k, i) === 1).length;

export function reasonOf(s: BillState, k: Room, i: number): string {
  const v = voteOf(s, k, i), m = MEMBERS[k][i];
  if (s.changed[k] && m.base !== m.chg) return v ? 'The change won me over.' : `The change lost me. ${NO[i % NO.length]}`;
  return v ? YES[i % YES.length] : NO[i % NO.length];
}

export function pick(s: BillState, id: string): BillState {
  const idea = IDEAS.find((x) => x.id === id);
  return idea ? { ...s, id: idea.id, name: idea.name } : s;
}

export function ask(s: BillState, k: Room, i: number): BillState {
  const asked = s.asked[k].includes(i) ? s.asked[k] : [...s.asked[k], i];
  return { ...s, asked: { ...s.asked, [k]: asked }, heard: { ...s.heard, [k]: i } };
}

export function toggleChange(s: BillState, k: Room): BillState {
  return { ...s, changed: { ...s.changed, [k]: !s.changed[k] }, asked: { ...s.asked, [k]: [] }, heard: { ...s.heard, [k]: null }, result: { ...s.result, [k]: null } };
}

export function callVote(s: BillState, k: Room): BillState {
  const everyone = MEMBERS[k].map((_, i) => i);
  return { ...s, asked: { ...s.asked, [k]: everyone }, result: { ...s.result, [k]: yesCount(s, k) >= NEED[k] ? 'passed' : 'failed' } };
}

export function retry(s: BillState, k: Room): BillState {
  return { ...s, asked: { ...s.asked, [k]: [] }, changed: { ...s.changed, [k]: false }, result: { ...s.result, [k]: null }, heard: { ...s.heard, [k]: null } };
}

// Replay from the committee: both rooms and the guess start over; the idea stays.
export function replay(s: BillState): BillState {
  return { ...START, id: s.id, name: s.name };
}
