// The veto fight (chapter 5, steps 503, 505): override takes two-thirds of both rooms, 6 of 9 in each.
// A change wins a senator and loses a House member.
export interface VetoState {
  changed: boolean;
  called: boolean;
  guess: number | null;
}

export const START: VetoState = { changed: false, called: false, guess: null };
export const NEED = 6;
export const counts = (s: VetoState): [number, number] => (s.changed ? [6, 6] : [7, 5]);
export const overridden = (s: VetoState) => counts(s).every((n) => n >= NEED);

export const CHECK_OPTIONS = ['A simple majority', 'Two-thirds of both rooms', 'A ruling from the Supreme Court'];
export const CHECK_ANSWER = 1;
