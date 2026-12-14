// Who handles it?'s scene: three piles, local, state and federal; once all are sorted, misplaced ones go dashed.
import { type PicFn } from '../pictures';
import { ITEMS, LEVEL_NAMES, START, done, type HomeState } from './home';

export const HOME_PICTURES: Record<number, PicFn> = {
  603: ({ toys }) => {
    const s = (toys.home as HomeState | undefined) ?? START, finished = done(s);
    return {
      svg: LEVEL_NAMES.map(([level, title], j) => `<rect x="${12 + j * 116}" y="8" width="104" height="184" rx="8" fill="var(--paper)"/><text x="${64 + j * 116}" y="28" text-anchor="middle" font-size="12" font-weight="600" fill="var(--ink)">${title}</text>` +
        ITEMS.map((item, i) => [item, i] as const).filter(([, i]) => s.sorted[i] === level).map(([item], k) => {
          const wrong = finished && item.level !== level;
          return `<rect x="${18 + j * 116}" y="${38 + k * 26}" width="92" height="22" rx="5" fill="${wrong ? 'var(--card)' : 'var(--soft)'}" stroke="var(--ink)" stroke-width="${wrong ? 2 : 0}" ${wrong ? 'stroke-dasharray="4 3"' : ''}/><text x="${64 + j * 116}" y="${53 + k * 26}" text-anchor="middle" font-size="10" fill="var(--ink)">${item.short}</text>`;
        }).join('')).join(''),
      caption: finished ? 'Dashed = in the wrong pile' : 'Three levels',
    };
  },
  605: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
