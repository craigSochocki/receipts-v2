// Be the Speaker's scenes: the pile of 6 bills (tap one to give it a slot) over your party of 9.
import { BG, INK, MINI, esc, type Dot, type PicFn } from '../pictures';
import { PILE, SLOTS, START, pleased, upset, type SpeakerState } from './speaker';

const speakerOf = (toys: Record<string, unknown>) => (toys.speaker as SpeakerState | undefined) ?? START;

function pile(s: SpeakerState, tappable: boolean): string {
  return PILE.map((bill, i) => {
    const x = 12 + (i % 3) * 116, y = 4 + Math.floor(i / 3) * 48, on = s.scheduled.includes(bill.id);
    const tap = tappable ? ` data-p="${bill.id}" class="dot" tabindex="0" role="button" aria-label="${esc(bill.name)}" aria-pressed="${on}"` : '';
    return `<g${tap}><rect ${bill.id === 'mine' ? 'data-k="bill" ' : ''}x="${x}" y="${y}" width="104" height="40" rx="8" fill="${on ? INK : 'var(--card)'}" stroke="${INK}" stroke-width="${bill.id === 'mine' ? 3 : 1}"/><text x="${x + 52}" y="${y + 25}" text-anchor="middle" font-size="12" fill="${on ? 'var(--bg)' : INK}">${esc(bill.name)}</text></g>`;
  }).join('') + `<text x="180" y="112" text-anchor="middle" font-size="11" fill="var(--mid)">Your party: filled = their bill got a slot</text>`;
}

const pilePicture = (tappable: boolean): PicFn => ({ toys }) => {
  const s = speakerOf(toys), ok = pleased(s);
  return {
    svg: pile(s, tappable),
    caption: `${s.scheduled.length} of ${SLOTS} slots used. ${upset(s)} upset.`,
    cast: (i): Dot => ({ x: 180 + (MINI[i].x - 180) * 0.42, y: 186 + (MINI[i].y - 178) * 0.42, r: 6, f: ok.has(i) ? INK : BG, o: 1, sw: 2 }),
  };
};

export const SPEAKER_PICTURES: Record<number, PicFn> = {
  10: pilePicture(false),
  11: pilePicture(true),
  12: pilePicture(false),
  15: () => ({ svg: `<text x="180" y="100" text-anchor="middle" font-size="40" fill="var(--soft)">?</text>`, caption: 'Predict, then reveal' }),
};
