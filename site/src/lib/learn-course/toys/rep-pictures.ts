// Find your rep's scene: both chambers, your sample House dot and your state's senators lit.
import { HEMI, MID, SOFT, chambers, repPick, type Dot, type PicFn } from '../pictures';

export const REP_PICTURES: Record<number, PicFn> = {
  105: ({ toys }) => {
    const rep = repPick(toys);
    const caption = rep.repIdx === null ? '435 members of the House' : rep.st && rep.st !== 'DC' ? 'Your rep (PLACEHOLDER) and your 2 senators' : 'Your rep (PLACEHOLDER dot)';
    return {
      svg: chambers('r', rep),
      caption,
      cast: (i): Dot => {
        const p = HEMI[203 + i];
        return { x: p.x, y: p.y, r: 2.2, f: rep.repIdx === null ? MID : SOFT, o: 0, sw: 0 };
      },
    };
  },
};
