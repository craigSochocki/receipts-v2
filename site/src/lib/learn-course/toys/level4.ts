// Level 4: one real floor motion per toy, in rooms of 9 (cloture, suspension, tabling, recommit).
export interface Level4State {
  cloture: { changed: boolean; called: boolean };
  suspension: { a: 'fast' | 'slot' | null; b: 'fast' | 'slot' | null; run: boolean };
  table: 'up' | 'tab' | null;
  recommit: '1' | '0' | null;
  guess: number | null;
}

export const START: Level4State = { cloture: { changed: false, called: false }, suspension: { a: null, b: null, run: false }, table: null, recommit: null, guess: null };

export const clotureYes = (s: Level4State) => (s.cloture.changed ? 6 : 5);

// Highway repairs has 5 of 9, the post office name 9 of 9. The fast track needs 6; there is one slot.
export function suspensionResult(s: Level4State): string {
  const { a, b, run } = s.suspension;
  if (!run) return '';
  if (!a || !b) return 'Pick a path for both bills.';
  if (a === 'fast') return 'Highway repairs had 5 of 9, short of the 6 a fast track needs. It failed.' + (b === 'slot' ? ' And your slot went to a bill that would have passed the fast way.' : '');
  if (b === 'slot') return 'Only one slot. One bill sat in the pile.';
  return 'Both pass. The popular bill took the fast track, and your one slot went to the close one. Keep scrolling.';
}

export const CHECK_OPTIONS = ['Yes, 55 is a majority', 'Not if senators keep debating: ending debate takes 60', 'Only if the president agrees'];
export const CHECK_ANSWER = 1;
