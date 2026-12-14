// Follow the money, deeper (chapter 3, steps 303, 305): three ways money reaches a race, and how much
// of each trail is public. visible: 2 named in full, 1 one more step to follow, 0 can stay hidden.
export const PATHS = [
  { name: 'Gift to the campaign', visible: 2, says: "The campaign files the giver's name, job and amount for every gift over $200." },
  { name: 'Gift through a PAC', visible: 1, says: 'The PAC files who gave to it, and the campaign files the PAC. You can follow it, one more step.' },
  { name: 'Outside group', visible: 0, says: 'Some outside groups report what they spend on ads but not who gave them the money.' },
];

export interface PathsState {
  seen: number[];
  guess: number | null;
}

export const START: PathsState = { seen: [], guess: null };
export const see = (s: PathsState, i: number): PathsState => (s.seen.includes(i) ? s : { ...s, seen: [...s.seen, i] });

export const CHECK_OPTIONS = ['Gifts to the campaign', 'Gifts through a PAC', 'Some outside groups'];
export const CHECK_ANSWER = 2;
