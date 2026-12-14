// Run for the seat's scene: the primary and the general as two rooms of 9; filled = votes for you.
import { SOFT, room9, yesFill, type PicFn } from '../pictures';
import { START, outcome, type RunState } from './run';

export const RUN_PICTURES: Record<number, PicFn> = {
  203: ({ toys }) => {
    const r = outcome((toys.run as RunState | undefined) ?? START);
    const fill = (n: number | undefined) => (n === undefined ? () => SOFT : yesFill(n));
    return {
      svg: room9(95, 150, 0.42, fill(r?.primary), 'Primary', 'Your party only') + room9(265, 150, 0.42, fill(r?.general), 'General', 'Whole district'),
      caption: r ? 'Filled = votes for you' : 'Two races to win',
    };
  },
  205: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
