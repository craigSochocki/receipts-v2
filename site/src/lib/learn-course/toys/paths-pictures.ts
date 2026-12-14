// Follow the money, deeper: a line per path from donor to campaign; a dashed line can hide its source.
import { INK, MID, SOFT, type PicFn } from '../pictures';
import { PATHS, START, type PathsState } from './paths';

export const PATHS_PICTURES: Record<number, PicFn> = {
  303: ({ toys }) => {
    const s = (toys.paths as PathsState | undefined) ?? START;
    return {
      svg: PATHS.map((p, i) => {
        const y = 40 + i * 55, on = s.seen.includes(i), fill = p.visible === 2 ? INK : p.visible === 1 ? MID : 'var(--card)';
        return `<circle cx="40" cy="${y}" r="12" fill="${on ? fill : SOFT}" stroke="var(--ink)" stroke-width="1.5" ${on && !p.visible ? 'stroke-dasharray="3 3"' : ''}/><line x1="54" y1="${y}" x2="292" y2="${y}" stroke="var(--mid)" stroke-width="2" ${p.visible === 0 ? 'stroke-dasharray="6 5"' : ''}/><circle cx="310" cy="${y}" r="12" fill="var(--ink)"/><text x="173" y="${y - 8}" text-anchor="middle" font-size="12" fill="var(--ink)">${p.name}</text>`;
      }).join(''),
      caption: 'Donor on the left, campaign on the right',
    };
  },
  305: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
