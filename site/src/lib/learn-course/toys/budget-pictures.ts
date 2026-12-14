// Pass a budget's scene: stacked blocks per area, and the room of 9; filled = backs the budget.
import { INK, room9, type PicFn } from '../pictures';
import { AREAS, START, backs, left, yesCount, type BudgetState } from './budget';

export const BUDGET_PICTURES: Record<number, PicFn> = {
  403: ({ toys }) => {
    const s = (toys.budget as BudgetState | undefined) ?? START;
    return {
      svg: AREAS.map((t, k) => `<text x="${30 + k * 55}" y="118" text-anchor="middle" font-size="11" fill="var(--ink)">${t}</text>` +
        Array.from({ length: s.blocks[k] }, (_, j) => `<rect x="${14 + k * 55}" y="${96 - j * 12}" width="32" height="10" rx="2" fill="${INK}"/>`).join('')).join('') +
        room9(290, 110, 0.38, (i) => (backs(s, i) ? INK : 'var(--card)'), 'The room', 'Filled = backs it'),
      caption: `${left(s)} blocks left, ${yesCount(s)} of 9 yes`,
    };
  },
  405: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
