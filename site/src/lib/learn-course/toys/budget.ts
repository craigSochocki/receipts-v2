// Pass a budget (chapter 4, steps 403, 405): split 9 blocks of money across four areas before the
// deadline. Each member backs the budget only if their area gets enough; you need 5 of 9.
export const AREAS = ['Defense', 'Health', 'Roads', 'Schools'];
export const POT = 9;
// Each member's [area, blocks wanted].
export const WANTS: [number, number][] = [[0, 4], [0, 4], [0, 4], [1, 3], [1, 3], [1, 3], [2, 3], [2, 3], [3, 2]];

export interface BudgetState {
  blocks: number[];
  called: boolean | null;
  guess: number | null;
}

export const START: BudgetState = { blocks: [0, 0, 0, 0], called: null, guess: null };

export const left = (s: BudgetState) => POT - s.blocks.reduce((a, b) => a + b, 0);
export const backs = (s: BudgetState, i: number) => s.blocks[WANTS[i][0]] >= WANTS[i][1];
export const yesCount = (s: BudgetState) => WANTS.filter((_, i) => backs(s, i)).length;

export function adjust(s: BudgetState, area: number, by: 1 | -1): BudgetState {
  if (by > 0 && left(s) < 1) return s;
  const blocks = s.blocks.map((n, k) => (k === area ? Math.max(0, n + by) : n));
  return { ...s, blocks, called: null };
}

export const CHECK_OPTIONS = ['Nothing changes', 'Parts of the government shut down', 'The president sets the budget alone'];
export const CHECK_ANSWER = 1;
