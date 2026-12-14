// Be the Speaker's scene: the pile of six bills (tap one to give it a slot) over your party of 9.
import { BG, INK, MINI, type Dot, type Pic, type PicFn } from '../pictures';
import { PILE, START, pleased, upset, type SpeakerState } from './speaker';

const pile = (toys: Record<string, unknown>): Pic => {
  const s = (toys.speaker as SpeakerState | undefined) ?? START;
  const ok = pleased(s);
  const bills = PILE.map((b, i) => {
    const x = 12 + (i % 3) * 116, y = 4 + Math.floor(i / 3) * 48, on = s.picked.includes(b.id);
    return `<g data-p="${b.id}" class="dot" tabindex="0" role="button" aria-pressed="${on}" aria-label="${b.name}"><rect ${b.id === 'mine' ? 'data-k="bill"' : ''} x="${x}" y="${y}" width="104" height="40" rx="8" fill="${on ? INK : 'var(--card)'}" stroke="var(--ink)" stroke-width="${b.id === 'mine' ? 3 : 1}"/><text x="${x + 52}" y="${y + 25}" text-anchor="middle" font-size="12" fill="${on ? 'var(--card)' : INK}">${b.name}</text></g>`;
  }).join('');
  return {
    svg: bills + `<text x="180" y="112" text-anchor="middle" font-size="11" fill="var(--mid)">Your party: filled = their bill got a slot</text>`,
    caption: `${s.picked.length} of 3 slots used. ${upset(s)} upset.`,
    cast: (i): Dot => ({ x: 180 + (MINI[i].x - 180) * 0.42, y: 186 + (MINI[i].y - 178) * 0.42, r: 6, f: ok.has(i) ? INK : BG, o: 1, sw: 2 }),
  };
};

export const SPEAKER_PICTURES: Record<number, PicFn> = {
  10: ({ toys }) => pile(toys),
  11: ({ toys }) => pile(toys),
  12: ({ toys }) => pile(toys),
  15: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
