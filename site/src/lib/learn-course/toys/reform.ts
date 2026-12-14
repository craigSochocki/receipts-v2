// Weigh a reform (chapter 7, steps 703, 705). PLACEHOLDER: the case for and against each reform is the
// prototype's draft and needs sourcing; the reveal (what places that tried it found) is still to come.
export const REFORMS = [
  { id: 'map', name: 'Independent district maps', pro: 'A commission, not lawmakers, draws the lines, so fewer seats are drawn to be safe.', con: 'Commissions can still lean one way, and natural sorting of voters keeps many seats safe.' },
  { id: 'term', name: 'Term limits', pro: 'New members arrive often, so fewer careers are built around one seat.', con: 'New members know less, so staff and lobbyists may gain power.' },
  { id: 'match', name: 'Matching small donations', pro: 'Public money multiplies small gifts, so candidates court regular voters.', con: 'It costs taxpayers, and big outside money can still flow around it.' },
];

export type Prediction = 'y' | 's' | 'n';

export interface ReformState {
  reform: string | null;
  prediction: Prediction | null;
  guess: number | null;
}

export const START: ReformState = { reform: null, prediction: null, guess: null };

export const CHECK_OPTIONS = ['Yes', 'No'];
export const CHECK_ANSWER = 1;
