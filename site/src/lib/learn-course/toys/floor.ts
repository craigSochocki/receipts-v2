// Read the floor (steps 161, 162): a real stretch of House debate, paused at each motion for a guess.
// The lines are verbatim from the Congressional Record for July 20, 2023 (pages H3866-H3868): debate on
// amendments en bloc No. 4 to H.R. 3935, the FAA bill, trimmed to the procedural turns (Craig's pick,
// Dec 14, 2026). Speeches are cut to their first sentence.

export type Speaker = 'chair' | 'mgr' | 'opp' | 'mem';

export const CLIP_SOURCE = 'https://www.govinfo.gov/content/pkg/CREC-2023-07-20/html/CREC-2023-07-20-pt1-PgH3863-4.htm';

export const LINES: [Speaker, string, string][] = [
  ['chair', 'Chair', 'Pursuant to House Resolution 597, the gentleman from Missouri (Mr. Graves) and the gentleman from Washington (Mr. Larsen) each will control 10 minutes.'],
  ['chair', 'Chair', 'The Chair recognizes the gentleman from Missouri.'],
  ['mgr', 'Mr. Graves (Missouri)', 'Mr. Chair, I yield myself such time as I may consume.'],
  ['mgr', 'Mr. Graves (Missouri)', 'Mr. Chair, I reserve the balance of my time.'],
  ['opp', 'Mr. Larsen (Washington)', 'Mr. Chair, I rise in support of this en bloc.'],
  ['opp', 'Mr. Larsen (Washington)', 'Mr. Chair, I urge all Members to support this en bloc amendment, and I reserve the balance of my time.'],
  ['mgr', 'Mr. Graves (Missouri)', 'Mr. Chair, I yield 3 minutes to the gentleman from Indiana (Mr. Yakym).'],
  ['mem', 'Mr. Yakym (Indiana)', 'Mr. Chair, I thank the chairman for yielding and for his incredible work on this FAA reauthorization bill.'],
  ['opp', 'Mr. Larsen (Washington)', 'Mr. Chair, I recommend that folks vote for this en bloc, and I yield back the balance of my time.'],
  ['mgr', 'Mr. Graves (Missouri)', 'Mr. Chair, I yield back the balance of my time.'],
  ['chair', 'Chair', 'The question is on the amendments en bloc offered by the gentleman from Missouri (Mr. Graves).'],
  ['chair', 'The Record', 'The question was taken; and the Acting Chair announced that the ayes appeared to have it.'],
  ['opp', 'Mr. Larsen (Washington)', 'Mr. Chair, I demand a recorded vote.'],
  ['chair', 'Chair', 'Pursuant to clause 6 of rule XVIII, further proceedings on the amendments en bloc offered by the gentleman from Missouri will be postponed.'],
];

export interface Pause {
  q: string;
  options: string[];
  answer: number;
  why: string;
}

// Before line n is read, the clip stops and asks what comes next.
export const PAUSES: Record<number, Pause> = {
  4: { q: 'Mr. Graves just reserved the balance of his time. What happens next?', options: ['The other side gets its turn', 'The vote starts', 'Mr. Graves keeps talking'], answer: 0, why: 'Reserving saves the minutes left for later. Debate goes back and forth, so Mr. Larsen, who controls the other 10 minutes, speaks next.' },
  6: { q: 'Both sides have reserved. A member on Mr. Graves\'s side wants to speak. How do they get the floor?', options: ['Mr. Graves yields them some of his minutes', 'They just start talking', 'The chair picks someone at random'], answer: 0, why: 'Members speak on time someone hands them. Yielding 3 minutes gives that member 3 of the side\'s 10.' },
  10: { q: 'Both sides have yielded back their time. What happens next?', options: ['The chair puts the question to a vote', 'Debate starts over', 'The bill goes back to committee'], answer: 0, why: 'Yielding back gives up the minutes left. With no time left on either side, debate ends and the chair asks for the vote.' },
  12: { q: 'By voice, the ayes appear to have it. What can a member do now?', options: ['Nothing, it is final', 'Demand a recorded vote, with each member\'s name', 'Ask for more debate'], answer: 1, why: 'A voice vote leaves no names behind. A member can demand a recorded vote, so each member\'s vote goes on the record, if enough members back the demand.' },
  13: { q: 'A recorded vote was demanded. What does the chair do?', options: ['Holds the vote right now', 'Postpones it, to hold later with other votes', 'Drops the changes'], answer: 1, why: 'House rules let the chair postpone these votes and hold several in a row later. This one came back the same day.' },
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

export const CHECK_OPTIONS = ['They are lost', 'They are saved for later in the debate', 'They go to the other side'];
export const CHECK_ANSWER = 1;
