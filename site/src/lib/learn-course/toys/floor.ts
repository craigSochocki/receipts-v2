// Read the floor (steps 161, 162): a stretch of floor debate, paused at each motion for a guess.
// PLACEHOLDER: these lines were written for the prototype. The real page uses one hand-trimmed clip
// from the chapter's real bill, from the Congressional Record, which the pipeline does not fetch yet.

export type Speaker = 'chair' | 'mgr' | 'opp' | 'mem';

export const LINES: [Speaker, string, string][] = [
  ['chair', 'Chair', "The Chair recognizes the bill's manager."],
  ['mgr', 'Manager', 'I yield myself such time as I may consume.'],
  ['mgr', 'Manager', 'This bill does what it says on the tin, and I urge a yes vote.'],
  ['mgr', 'Manager', 'I reserve the balance of my time.'],
  ['opp', 'Other side', 'I yield two minutes to a member from my side.'],
  ['mem', 'Member', 'I rise in opposition. This bill costs too much and helps too few...'],
  ['chair', 'Chair', "The member's time has expired."],
  ['mem', 'Member', 'I ask unanimous consent to revise and extend my remarks.'],
  ['chair', 'Chair', 'Without objection, so ordered.'],
  ['opp', 'Other side', 'I make a point of order that a quorum is not present.'],
  ['chair', 'Chair', 'Members will record their presence by electronic device.'],
  ['chair', 'Chair', 'A quorum is present. Debate continues.'],
];

export interface Pause {
  q: string;
  options: string[];
  answer: number;
  why: string;
}

// Before line n is read, the clip stops and asks what comes next.
export const PAUSES: Record<number, Pause> = {
  4: { q: 'The manager just reserved their time. What happens next?', options: ['The other side gets its turn', 'The vote starts', 'The manager keeps talking'], answer: 0, why: 'Reserving saves leftover minutes. Debate time goes back and forth between the two sides, and each side hands out its minutes. That is yielding.' },
  6: { q: 'The member is mid-sentence and their two minutes run out. What happens?', options: ['They finish their thought', 'The chair taps the gavel: time is up', 'The vote starts'], answer: 1, why: 'Debate runs on a strict clock. When time is up, the chair gavels, even mid-sentence.' },
  8: { q: 'The member asks unanimous consent. What happens next?', options: ['Someone objects', 'No one objects, so it is done', 'A recorded vote is called'], answer: 1, why: 'Unanimous consent means no one objects. Routine requests like this pass in one line. A single objection would block it.' },
  10: { q: 'Someone says not enough members are present. What happens next?', options: ['The vote is postponed', 'Members are counted and bells ring', 'The bill passes'], answer: 1, why: 'A quorum is a majority of the House, 218. Bells ring across the Capitol and members come and record that they are there.' },
};

export interface FloorState {
  at: number;
  answers: Record<number, number>;
  guess: number | null;
}

export const START: FloorState = { at: 0, answers: {}, guess: null };
export const finished = (s: FloorState) => s.at >= LINES.length;
export const waiting = (s: FloorState) => PAUSES[s.at] !== undefined && s.answers[s.at] === undefined;
export const readNext = (s: FloorState): FloorState => (finished(s) || waiting(s) ? s : { ...s, at: s.at + 1 });
export const answer = (s: FloorState, choice: number): FloorState => ({ ...s, answers: { ...s.answers, [s.at]: choice } });

export const CHECK_OPTIONS = ['It passes anyway', 'The request fails', 'A vote is held'];
export const CHECK_ANSWER = 1;
