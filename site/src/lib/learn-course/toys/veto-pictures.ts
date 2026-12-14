// The veto fight's scene: the House and the Senate as rooms of 9; filled = votes to override.
import { room9, yesFill, type PicFn } from '../pictures';
import { START, counts, type VetoState } from './veto';

export const VETO_PICTURES: Record<number, PicFn> = {
  503: ({ toys }) => {
    const [h, s] = counts((toys.veto as VetoState | undefined) ?? START);
    return { svg: room9(95, 150, 0.42, yesFill(h), 'House', `${h} of 9, need 6`) + room9(265, 150, 0.42, yesFill(s), 'Senate', `${s} of 9, need 6`), caption: 'Two-thirds of both rooms' };
  },
  505: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
