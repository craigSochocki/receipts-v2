// Follow a dollar (steps 23, 25): a made-up donor, PAC and vote, four stops like a bill.
export const STOPS = ['Donor', 'PAC', 'Campaign', 'Vote'];
export const STOP_LINES = ['', 'A donor gives $500 to a PAC.', 'The PAC gives to your campaign.', 'You vote on a bill the PAC wanted.'];

export interface DollarState {
  at: number;
  guess: number | null;
}

export const START: DollarState = { at: 0, guess: null };
export const LAST = STOPS.length - 1;
export const next = (s: DollarState): DollarState => (s.at < LAST ? { ...s, at: s.at + 1 } : s);

export const CHECK_OPTIONS = ['Yes', 'No'];
export const CHECK_ANSWER = 1;
