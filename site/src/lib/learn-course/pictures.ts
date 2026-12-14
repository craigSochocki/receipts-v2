// The pinned picture above the /learn steps: one SVG scene per step, plus a cast of 9 member dots that
// glide between steps with CSS transforms. Ported from the prototype's draw() and castFor(). Every
// scene here is built from constants; a toy that shows text from the pipeline escapes it with esc().

export interface Dot {
  x: number;
  y: number;
  r: number;
  f: string;
  o: number;
  sw: number;
  at?: Record<string, string>;
}

export interface Pic {
  svg: string;
  caption: string;
  cast?: (i: number) => Dot;
  // Timed beats after the step becomes active, in ms; the scene is redrawn with phase 1, 2, ...
  phases?: number[];
}

export interface PicContext {
  phase: number;
  toys: Record<string, unknown>;
}

export type PicFn = (ctx: PicContext) => Pic;

export const esc = (t: unknown) =>
  String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c] as string);

export const INK = 'var(--ink)';
// Hollow fills match the app's card, so a "no" dot reads as empty.
export const BG = 'var(--card)';
export const SOFT = 'var(--soft)';
export const MID = 'var(--mid)';

// The House as a 12-row hemicycle of 435 dots, left to right.
export const HEMI = (() => {
  const rows = 12, r0 = 38, r1 = 100, cx = 108, cy = 186;
  const rs = [...Array(rows)].map((_, j) => r0 + ((r1 - r0) * j) / (rows - 1));
  const total = rs.reduce((a, b) => a + b, 0);
  const n = rs.map((r) => Math.round((435 * r) / total));
  n[rows - 1] += 435 - n.reduce((a, b) => a + b, 0);
  const points: { x: number; y: number; t: number; row: number }[] = [];
  rs.forEach((r, j) => {
    for (let s = 0; s < n[j]; s++) {
      const t = Math.PI * (1 - s / (n[j] - 1));
      points.push({ x: cx + r * Math.cos(t), y: cy - r * Math.sin(t), t, row: j });
    }
  });
  return points.sort((a, b) => b.t - a.t);
})();

// Nine House seats near the middle of the back rows: the "room of 9" is cut from these.
export const SLICE = [9, 10, 11].flatMap((j) =>
  HEMI.map((p, i) => [i, p] as const)
    .filter(([, p]) => p.row === j)
    .sort((a, b) => Math.abs(a[1].t - Math.PI / 2) - Math.abs(b[1].t - Math.PI / 2))
    .slice(0, 3)
    .sort((a, b) => b[1].t - a[1].t)
    .map(([i]) => i),
);

// The room of 9: two rows of a small hemicycle.
export const MINI = [
  ...[0, 1, 2, 3].map((s) => ({ r: 48, t: Math.PI * (1 - s / 3) })),
  ...[0, 1, 2, 3, 4].map((s) => ({ r: 88, t: Math.PI * (1 - s / 4) })),
].map((q) => ({ x: 180 + q.r * Math.cos(q.t), y: 178 - q.r * Math.sin(q.t) }));

// A tile map of the states, two senator dots per tile.
export const TILES = 'AK0,0 ME10,0 VT9,1 NH10,1 WA0,2 ID1,2 MT2,2 ND3,2 MN4,2 IL5,2 WI6,2 MI7,2 NY8,2 RI9,2 MA10,2 OR0,3 NV1,3 WY2,3 SD3,3 IA4,3 IN5,3 OH6,3 PA7,3 NJ8,3 CT9,3 CA0,4 UT1,4 CO2,4 NE3,4 MO4,4 KY5,4 WV6,4 VA7,4 MD8,4 DE9,4 AZ1,5 NM2,5 KS3,5 AR4,5 TN5,5 NC6,5 SC7,5 OK3,6 LA4,6 MS5,6 AL6,6 GA7,6 HI0,7 TX3,7 FL8,7'
  .split(' ')
  .map((t) => {
    const [c, r] = t.slice(2).split(',');
    return [t.slice(0, 2), +c, +r] as const;
  });

export interface RepPick {
  repIdx: number | null;
  st: string | null;
}

export function repPick(toys: Record<string, unknown>): RepPick {
  const rep = toys.rep as Partial<RepPick> | undefined;
  return { repIdx: rep?.repIdx ?? null, st: rep?.st ?? null };
}

// Both chambers side by side. mode h: House lit; s: Senate lit (WY and CA picked out); r: your rep and state.
export function chambers(mode: 'h' | 's' | 'r', rep: RepPick): string {
  const hOp = mode === 's' ? 0.07 : 1, sOp = mode === 'h' ? 0.08 : 1;
  const house = HEMI.map((p, i) => {
    const me = mode !== 's' && rep.repIdx === i;
    const fill = me ? 'var(--you)' : rep.repIdx === null ? 'var(--hou)' : SOFT;
    return `<circle data-k='hs${i}' cx='${p.x.toFixed(1)}' cy='${p.y.toFixed(1)}' r='${me ? 4.5 : 2.2}' fill='${fill}'/>`;
  }).join('');
  const senate = TILES.map(([st, c, r], q) => {
    const x = 218 + c * 12.4, y = 50 + r * 12.4;
    const hi = mode === 's' ? st === 'WY' || st === 'CA' : mode === 'r' && st === rep.st;
    const tile = `<rect x='${x.toFixed(1)}' y='${y.toFixed(1)}' width='11.4' height='11.4' rx='2' fill='${hi && mode === 'r' ? MID : SOFT}'/>`;
    const dots = [3.2, 8.2].map((d, di) => {
      const fill = hi ? (mode === 'r' ? 'var(--you)' : INK) : mode === 'r' && rep.st ? SOFT : 'var(--sen)';
      return `<circle data-k='ss${q * 2 + di}' cx='${(x + d).toFixed(1)}' cy='${(y + 5.7).toFixed(1)}' r='2' fill='${fill}'/>`;
    }).join('');
    return tile + dots;
  }).join('');
  return `<rect data-k='h' x='4' y='30' width='206' height='164' rx='8' fill='var(--card)' opacity='${hOp}'/><g opacity='${hOp}'><line x1='108' y1='84' x2='108' y2='58' stroke='var(--ink)' stroke-width='.75'/><circle cx='108' cy='84' r='2' fill='var(--ink)'/><text x='108' y='52' text-anchor='middle' font-size='12' font-weight='600' fill='var(--hou)'>House, 435</text>${house}</g><rect data-k='s' x='214' y='30' width='142' height='126' rx='8' fill='var(--card)' opacity='${sOp}'/><g opacity='${sOp}'><text x='285' y='44' text-anchor='middle' font-size='12' font-weight='600' fill='var(--sen)'>Senate, 100</text>${senate}</g>`;
}

export const BILL = (x: number, y: number, w: number, h: number, sw = 1.5) =>
  `<rect data-k="bill" x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.max(2, w * 0.06)}" fill="var(--card)" stroke="var(--ink)" stroke-width="${sw}"/>` +
  [0, 1, 2, 3, 4].map((j) => `<rect data-k="bl${j}" x="${(x + w * 0.15).toFixed(1)}" y="${(y + h * (0.18 + j * 0.155)).toFixed(1)}" width="${(w * (j % 2 ? 0.45 : 0.7)).toFixed(1)}" height="${Math.max(1.2, h * 0.023).toFixed(1)}" fill="var(--mid)"/>`).join('');
export const BILL_CHIP = (x: number, y: number) => BILL(x, y, 24, 30, 1.2);

// Seats in MINI sit 40 apart at the closest, so a radius of 16 leaves a gap between neighbors.
const ROOM9_SEAT_R = 16;

export const room9 = (cx: number, cy: number, s: number, fill: (i: number) => string, label: string, sub?: string) => {
  const r = ROOM9_SEAT_R * s, labelY = cy + r + 14;
  return MINI.map((p, i) => `<circle cx="${(cx + (p.x - 180) * s).toFixed(1)}" cy="${(cy + (p.y - 178) * s).toFixed(1)}" r="${r.toFixed(1)}" fill="${fill(i)}" stroke="var(--ink)" stroke-width="1.5"/>`).join('') +
    `<text x="${cx}" y="${labelY.toFixed(1)}" text-anchor="middle" font-size="12" fill="var(--ink)">${label}</text>` +
    (sub ? `<text x="${cx}" y="${(labelY + 15).toFixed(1)}" text-anchor="middle" font-size="11" fill="var(--mid)">${sub}</text>` : '');
};

export const yesFill = (n: number, col = INK) => (i: number) => (i < n ? col : BG);

export const row = (labels: string[], hi: number) =>
  labels.map((t, i) => {
    const w = 320 / labels.length, x = 20 + i * w;
    return `<rect x="${x + 4}" y="60" width="${w - 8}" height="60" rx="8" fill="${i === hi ? INK : SOFT}"/><text x="${x + w / 2}" y="95" text-anchor="middle" font-size="11" fill="${i === hi ? BG : INK}">${t}</text>`;
  }).join('');

export const box = (label: string, dashed: boolean) =>
  `<rect x="110" y="40" width="140" height="100" rx="8" fill="none" stroke="var(--mid)" stroke-width="2" ${dashed ? 'stroke-dasharray="6 5"' : ''}/><text x="180" y="95" text-anchor="middle" font-size="13" fill="var(--mid)">${label}</text>`;

export const repPlaceholder = () =>
  `<circle cx="180" cy="90" r="30" fill="none" stroke="var(--mid)" stroke-width="2" stroke-dasharray="6 5"/><text x="180" y="150" text-anchor="middle" font-size="13" fill="var(--mid)">Your rep (PLACEHOLDER)</text>`;

// Bars that go hollow for each pull a choice went against.
export const pulls = (labels: string[], hurt: number[], x0 = 30, width = 300) =>
  labels.map((n, i) => {
    const w = width / labels.length, h = hurt.includes(i) ? 40 : 100;
    return `<rect x="${x0 + i * w + w / 2 - 25}" y="${130 - h}" width="50" height="${h}" fill="${hurt.includes(i) ? BG : INK}" stroke="var(--ink)" stroke-width="2"/><text x="${x0 + i * w + w / 2}" y="148" text-anchor="middle" font-size="12" fill="var(--ink)">${n}</text>`;
  }).join('');

const CHAPTER_NAMES = ['How does Congress work?', 'How do they get and keep the job?', 'Who pays them, and what does it buy?', 'What do they control?', 'Who checks them?', 'What about closer to home?', 'Is it working?'];
const chapterMap = (k: number): Pic => ({
  svg: CHAPTER_NAMES.map((t, i) => `<rect x="20" y="${6 + i * 27}" width="320" height="23" rx="5" fill="${i === k ? INK : 'var(--card)'}" stroke="var(--soft)"/><text x="32" y="${22 + i * 27}" font-size="12" fill="${i === k ? BG : INK}">${i + 1}. ${t}</text>`).join(''),
  caption: `Chapter ${k + 1} of 7`,
});

const ladder = (k: number) =>
  [...Array(7)].map((_, i) => `<rect x="${30 + i * 45}" y="${150 - (i + 1) * 18}" width="35" height="${(i + 1) * 18}" fill="${i < k ? INK : i === k ? MID : SOFT}"/>`).join('');

export const toyMarks = (j: number, rule: string) =>
  ['Bill', 'Speaker', 'Whip', 'Member', 'Dollar'].map((s, i) => `<circle cx="${50 + i * 65}" cy="80" r="20" fill="${i === j ? INK : i < j ? MID : SOFT}"/><text x="${50 + i * 65}" y="125" text-anchor="middle" font-size="12" fill="var(--ink)">${s}</text>`).join('') +
  `<text x="180" y="165" text-anchor="middle" font-size="12" fill="var(--mid)">New: ${esc(rule)}</text>`;

// ---- The cast of 9 ----

export const HIDDEN: (i: number) => Dot = (i) => ({ x: 42 + (MINI[i].x - 180) * 0.36, y: 196 + (MINI[i].y - 178) * 0.36, r: 4.5, f: SOFT, o: 0, sw: 0 });
export const inRoom = (i: number): Dot => ({ ...MINI[i], r: 13, f: SOFT, o: 1, sw: 1 });
const slice = (i: number, o: number): Dot => {
  const p = HEMI[SLICE[i]];
  return { x: p.x + 72, y: p.y, r: 3.6, f: INK, o, sw: 0 };
};
export const smallRow = (fill: string) => (i: number): Dot => ({ x: 135 + (MINI[i].x - 180) * 0.22, y: 190 + (MINI[i].y - 178) * 0.22, r: 3, f: fill, o: 1, sw: 0 });
export const COMMITTEE_SEATS = [{ x: 136, y: 54 }, { x: 180, y: 40 }, { x: 224, y: 54 }];
export const committeeFrame = (o: number) =>
  `<g data-fade="${o}" opacity='${o}'><rect x='104' y='18' width='152' height='58' rx='10' fill='none' stroke='var(--ink)' stroke-width='1.5'/><text x='180' y='12' text-anchor='middle' font-size='12' fill='var(--ink)'>Committee</text></g>`;
const WHIP_COLUMNS = (i: number) => (i < 4 ? { x: 80, y: 43 + i * 34 } : i < 7 ? { x: 180, y: 60 + (i - 4) * 34 } : { x: 280, y: 77 + (i - 7) * 34 });
export const whipColumn = WHIP_COLUMNS;
export const whipLabels = (o: number) =>
  `<g data-fade="${o}" opacity='${o}'>` + [['Sure', 80], ['Wavering', 180], ['Never', 280]].map(([t, x]) => `<text x='${x}' y='18' text-anchor='middle' font-size='12' fill='var(--ink)'>${t}</text>`).join('') + '</g>';

// ---- Scenes for the reading steps ----

const branches = (hi: boolean) =>
  ['President', 'Congress', 'Courts'].map((t, i) => `<rect data-k="b${i}" x="${15 + i * 115}" y="60" width="100" height="70" rx="8" fill="${hi && i === 1 ? INK : SOFT}"/><text x="${65 + i * 115}" y="100" text-anchor="middle" font-size="13" fill="${hi && i === 1 ? BG : INK}">${t}</text>`).join('');

const insideBranches = () => {
  const col = (x: number, t: string, rows: string[], hi: boolean) =>
    `<rect data-k='b${Math.round(x / 120)}' x='${x}' y='12' width='112' height='176' rx='8' fill='${hi ? INK : SOFT}'/><text x='${x + 56}' y='34' text-anchor='middle' font-size='13' font-weight='600' fill='${hi ? BG : INK}'>${t}</text>` +
    rows.map((r, j) => `<rect data-k='${hi ? 'hs'[j] : 'r' + x + '_' + j}' x='${x + 6}' y='${48 + j * 44}' width='100' height='36' rx='5' fill='${hi ? BG : 'var(--card)'}'/><text x='${x + 56}' y='${70 + j * 44}' text-anchor='middle' font-size='11' fill='var(--ink)'>${r}</text>`).join('');
  return col(4, 'Executive', ['President', 'Vice president', '15 departments'], false) + col(124, 'Congress', ['House, 435', 'Senate, 100'], true) + col(244, 'Courts', ['Supreme Court', 'Appeals courts', 'District courts'], false);
};

const capitol = () =>
  `<rect x='150' y='70' width='60' height='76' rx='3' fill='var(--card)' stroke='var(--mid)'/><rect data-k='h' x='40' y='80' width='110' height='56' rx='4' fill='var(--hou)' fill-opacity='.3' stroke='var(--hou)'/><rect data-k='s' x='210' y='80' width='110' height='56' rx='4' fill='var(--sen)' fill-opacity='.3' stroke='var(--sen)'/><circle cx='180' cy='108' r='24' fill='var(--card)' stroke='var(--mid)'/><circle cx='180' cy='108' r='14' fill='none' stroke='var(--mid)'/>` +
  ([[95, 108, 95, 40, 'House wing'], [265, 108, 265, 40, 'Senate wing'], [180, 108, 180, 172, 'Dome']] as const).map(([x, y, x2, y2, t]) =>
    `<line x1='${x}' y1='${y}' x2='${x2}' y2='${y2}' stroke='var(--ink)' stroke-width='.75'/><circle cx='${x}' cy='${y}' r='2.5' fill='var(--ink)'/><text x='${x2}' y='${y2 < y ? y2 - 6 : y2 + 14}' text-anchor='middle' font-size='12' font-weight='600' fill='${t[0] === 'H' ? 'var(--hou)' : t[0] === 'S' ? 'var(--sen)' : 'var(--ink)'}'>${t}</text>`).join('');

const twoRooms = () =>
  `<rect data-k="b1" x="8" y="8" width="344" height="184" rx="8" fill="var(--ink)"/><text x="180" y="30" text-anchor="middle" font-size="13" font-weight="600" fill="var(--card)">Congress</text><rect data-k="h" x="20" y="44" width="200" height="136" rx="6" fill="var(--card)"/><text x="120" y="117" text-anchor="middle" font-size="14" fill="var(--hou)" font-weight="600">House, 435</text><rect data-k="s" x="236" y="78" width="104" height="68" rx="6" fill="var(--card)"/><text x="288" y="117" text-anchor="middle" font-size="14" fill="var(--sen)" font-weight="600">Senate, 100</text>` +
  HEMI.map((_, i) => `<circle data-k="hs${i}" cx="120" cy="112" r="0" fill="var(--mid)"/>`).join('') +
  [...Array(100)].map((_, i) => `<circle data-k="ss${i}" cx="288" cy="112" r="0" fill="var(--mid)"/>`).join('');

const sliceOfNine = (phase: number) => {
  const ts = SLICE.map((i) => HEMI[i].t), a0 = Math.min(...ts) - 0.035, a1 = Math.max(...ts) + 0.035;
  const Q = (r: number, a: number) => `${(180 + r * Math.cos(a)).toFixed(1)} ${(186 - r * Math.sin(a)).toFixed(1)}`;
  return `<g transform='translate(72 0)' data-fade='${phase > 1 ? 0.15 : 1}' opacity='${phase > 1 ? 0.15 : 1}'>` +
    HEMI.map((p, i) => `<circle data-k='hs${i}' cx='${p.x.toFixed(1)}' cy='${p.y.toFixed(1)}' r='2.2' fill='var(--mid)'/>`).join('') +
    `</g><path data-fade='${phase === 1 ? 1 : 0}' d='M${Q(106, a1)} A106 106 0 0 1 ${Q(106, a0)} L${Q(82, a0)} A82 82 0 0 0 ${Q(82, a1)} Z' fill='none' stroke='var(--ink)' stroke-width='1.5' stroke-linejoin='round' opacity='${phase === 1 ? 1 : 0}'/>`;
};

const nineInRows = (fill: (i: number) => string, sw: (i: number) => number) =>
  [...Array(9)].map((_, i) => `<circle data-k="m${i}" cx="${60 + (i % 5) * 60}" cy="${i < 5 ? 65 : 130}" r="13" fill="${fill(i)}" stroke="var(--ink)" stroke-width="${sw(i)}"/>`).join('');

export const fourStops = (done: number, a: number): string => {
  const stops = ['Committee', 'Room', 'Other room', 'President'];
  return stops.map((t, i) => `<circle data-k="s${i}" cx="${45 + i * 90}" cy="90" r="22" fill="${i < done ? INK : i === done && a !== 2 ? MID : SOFT}"/><text x="${45 + i * 90}" y="140" text-anchor="middle" font-size="12" fill="var(--ink)">${t}</text>`).join('') +
    stops.slice(1).map((_, i) => `<line x1="${67 + i * 90}" y1="90" x2="${113 + i * 90}" y2="90" stroke="var(--mid)" stroke-width="2"/>`).join('') +
    [0, 1, 2].map((i) => `<circle cx="${37 + i * 8}" cy="${i === 1 ? 178 : 184}" r="3.2" fill="${done > 0 ? INK : MID}"/>`).join('') +
    [...Array(18)].map((_, i) => `<rect x="${207 + (i % 6) * 6.2}" y="${172 + Math.floor(i / 6) * 6.2}" width="5.2" height="5.2" rx="1" fill="${done > 2 ? INK : MID}"/>`).join('') +
    `<circle cx="315" cy="181" r="4.5" fill="${done > 3 ? INK : MID}"/>` + BILL_CHIP(33 + Math.min(done, 3) * 90, 30);
};

const billName = (toys: Record<string, unknown>) => {
  const bill = toys.bill as { name?: string } | undefined;
  return bill?.name ?? '';
};

const floorRoom = () =>
  `<path d='M60 170 A120 120 0 0 1 300 170' fill='none' stroke='var(--soft)' stroke-width='10' stroke-dasharray='3 5'/><path d='M90 170 A90 90 0 0 1 270 170' fill='none' stroke='var(--soft)' stroke-width='10' stroke-dasharray='3 5'/>` +
  `<rect x='160' y='150' width='40' height='18' rx='3' fill='var(--mid)'/><rect x='122' y='132' width='16' height='12' rx='2' fill='var(--mid)'/><rect x='222' y='132' width='16' height='12' rx='2' fill='var(--mid)'/>` +
  ([[130, 132, 130, 40, 'Majority lectern'], [230, 132, 230, 40, 'Minority lectern'], [180, 168, 180, 184, 'Chair']] as const).map(([x, y, x2, y2, t]) =>
    `<line x1='${x}' y1='${y}' x2='${x2}' y2='${y2}' stroke='var(--ink)' stroke-width='.75'/><circle cx='${x}' cy='${y}' r='2' fill='var(--ink)'/><text x='${x2}' y='${y2 < y ? y2 - 6 : y2 + 12}' text-anchor='middle' font-size='12' font-weight='600' fill='var(--ink)'>${t}</text>`).join('');

const houseCast = (rep: RepPick) => (i: number): Dot => {
  const k = 203 + i, p = HEMI[k], me = rep.repIdx === k;
  return { x: p.x, y: p.y, r: me ? 4.5 : 2.2, f: me ? 'var(--you)' : rep.repIdx === null ? MID : SOFT, o: 0, sw: 0 };
};

export const READING_PICTURES: Record<number, PicFn> = {
  99: () => ({ svg: [0, 1, 2].map((i) => `<rect data-k='b${i}' x='20' y='30' width='320' height='140' rx='10' fill='var(--soft)'/>`).join('') + `<text x='180' y='106' text-anchor='middle' font-size='16' font-weight='600' fill='var(--ink)'>Federal government</text>`, caption: 'One government for the whole country' }),
  100: () => ({ svg: `<rect x='14' y='24' width='332' height='152' rx='12' fill='none' stroke='var(--mid)'/><text x='180' y='44' text-anchor='middle' font-size='12' fill='var(--mid)'>Federal government</text>` + ['Write laws', 'Carry out laws', 'Judge laws'].map((t, i) => `<rect data-k='b${i}' x='${24 + i * 106}' y='56' width='100' height='104' rx='8' fill='var(--soft)'/><text x='${74 + i * 106}' y='112' text-anchor='middle' font-size='12' fill='var(--ink)'>${t}</text>`).join(''), caption: 'Three jobs' }),
  101: () => ({ svg: branches(false), caption: 'Three branches' }),
  102: () => ({ svg: insideBranches(), caption: 'Inside each branch' }),
  990: () => ({ svg: capitol(), caption: 'The Capitol, from above' }),
  103: () => ({ svg: twoRooms(), caption: 'The House and the Senate' }),
  104: ({ toys }) => ({ svg: chambers('h', repPick(toys)), caption: '435 members of the House', cast: houseCast(repPick(toys)) }),
  107: ({ toys }) => ({ svg: chambers('s', repPick(toys)), caption: 'Wyoming and California: 2 each', cast: houseCast(repPick(toys)) }),
  106: () => ({ ...chapterMap(0), cast: (i) => slice(i, 0) }),
  111: () => ({ svg: BILL(130, 35, 100, 130), caption: 'A bill: an idea written down', cast: (i) => slice(i, 0) }),
  108: ({ phase }) => ({
    svg: sliceOfNine(phase),
    caption: phase > 1 ? '9 members, for learning' : 'A slice of 9 from the House',
    cast: phase > 1 ? inRoom : (i) => slice(i, phase ? 1 : 0),
    phases: [500, 1500],
  }),
  112: ({ phase }) => ({
    svg: nineInRows((i) => (i < 3 ? MID : SOFT), (i) => (i < 3 ? 3 : 1)) + committeeFrame(phase ? 1 : 0),
    caption: 'A committee: a few members',
    cast: phase
      ? (i) => (i < 3 ? { ...COMMITTEE_SEATS[i], r: 13, f: MID, o: 1, sw: 3 } : { ...MINI[i], r: 9, f: SOFT, o: 0.15, sw: 1 })
      : (i) => ({ ...MINI[i], r: 13, f: i < 3 ? MID : SOFT, o: 1, sw: i < 3 ? 3 : 1 }),
    phases: [900],
  }),
  113: () => ({ svg: nineInRows((i) => (i < 5 ? INK : SOFT), () => 1), caption: '5 of 9 is a majority', cast: (i) => ({ ...MINI[i], r: 13, f: i < 5 ? INK : SOFT, o: 1, sw: 1 }) }),
  2: ({ toys }) => ({ svg: fourStops(0, 2), caption: billName(toys) ? `Your bill: ${billName(toys)}` : 'Four stops', cast: smallRow(MID) }),
  5: () => ({ svg: fourStops(2, 5), caption: 'The other room passes it', cast: smallRow(INK) }),
  6: () => ({ svg: fourStops(4, 6), caption: 'Signed into law', cast: smallRow(INK) }),
  7: () => ({ svg: box('Real bill (PLACEHOLDER)', true), caption: 'Died in committee' }),
  8: () => ({ svg: repPlaceholder(), caption: 'Seat on that committee?' }),
  121: () => ({ svg: `<circle cx="180" cy="45" r="18" fill="var(--ink)"/>` + [...Array(9)].map((_, i) => `<circle data-k="m${i}" cx="${60 + (i % 5) * 60}" cy="${i < 5 ? 110 : 160}" r="11" fill="var(--soft)"/>`).join(''), caption: 'The Speaker runs the House', cast: (i) => ({ ...MINI[i], r: 9, f: SOFT, o: 1, sw: 0 }) }),
  122: () => ({ svg: [...Array(12)].map((_, i) => (i === 0 ? BILL(20, 14, 45, 38, 2) : `<rect x="${20 + (i % 6) * 55}" y="${14 + Math.floor(i / 6) * 46}" width="45" height="38" rx="5" fill="var(--card)" stroke="var(--mid)"/>`)).join('') + [0, 1, 2].map((i) => `<rect x="${90 + i * 65}" y="110" width="50" height="34" rx="5" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="5 4"/>`).join(''), caption: 'Many bills, few slots' }),
  10: (ctx) => READING_PICTURES[122](ctx),
  13: () => ({ svg: [0, 1].map((i) => `<rect x="${70 + i * 120}" y="50" width="100" height="90" rx="8" fill="none" stroke="var(--mid)" stroke-width="2" stroke-dasharray="6 5"/><text x="${120 + i * 120}" y="100" text-anchor="middle" font-size="12" fill="var(--mid)">${i ? 'Rep. Speaker' : 'Dem. Speaker'}</text>`).join(''), caption: 'Enough support, no vote (PLACEHOLDER)' }),
  14: () => ({ svg: repPlaceholder(), caption: "In the Speaker's party?" }),
  131: ({ phase }) => ({
    svg: nineInRows((i) => (i < 4 ? INK : i < 7 ? MID : BG), () => 2) + whipLabels(phase ? 1 : 0),
    caption: 'Sure, wavering, never',
    cast: (i) => ({ ...(phase ? WHIP_COLUMNS(i) : MINI[i]), r: 13, f: i < 4 ? INK : i < 7 ? MID : BG, o: 1, sw: 2 }),
    phases: [900],
  }),
  132: () => ({ svg: row(['Favor', 'Pressure'], -1), caption: 'Two tools, both cost' }),
  17: () => ({ svg: box('Real vote (PLACEHOLDER)', true), caption: 'A few broke ranks' }),
  18: () => ({ svg: repPlaceholder(), caption: 'Stayed or broke?' }),
  141: () => ({ svg: row(['District', 'Party', 'Donors'], -1), caption: 'Three pulls' }),
  142: () => ({ svg: row(['District', 'Party', 'Donors'], -1), caption: 'Each one can cost you' }),
  21: () => ({ svg: box('Real vote (PLACEHOLDER)', true), caption: 'District versus party' }),
  151: () => ({ svg: row(['People', 'PACs'], -1), caption: 'Two kinds of givers' }),
  152: () => ({ svg: row(['Donor', 'PAC', 'Campaign', 'Vote'], -1), caption: 'Four stops, like a bill' }),
  24: () => ({ svg: repPlaceholder(), caption: "Your rep's dollar" }),
  160: () => ({ svg: floorRoom(), caption: 'The floor, from above' }),
  26: () => ({ svg: ['Bill', 'Speaker', 'Whip', 'Member', 'Dollar'].map((t, i) => `<circle cx="${50 + i * 65}" cy="80" r="20" fill="var(--ink)"/><text x="${50 + i * 65}" y="125" text-anchor="middle" font-size="12" fill="var(--ink)">${t}</text>`).join(''), caption: 'Five toys, first pass' }),
  27: () => ({ svg: ladder(1), caption: 'How deep you have gone' }),
  200: () => chapterMap(1),
  201: () => ({ svg: [...Array(12)].map((_, i) => `<rect x="${40 + (i % 4) * 72}" y="${20 + Math.floor(i / 4) * 55}" width="66" height="48" fill="${i === 5 ? INK : SOFT}"/>`).join(''), caption: 'One district, one seat' }),
  202: () => ({ svg: row(['Primary', 'General'], 0), caption: 'Two races to keep a seat' }),
  204: () => ({ svg: repPlaceholder(), caption: 'Primary and general' }),
  300: () => chapterMap(2),
  301: () => ({ svg: row(['Donor', 'Outside group', 'Ad'], 1), caption: 'Around the campaign' }),
  302: () => ({ svg: row(['Group', 'Lobbyist', 'Member'], 1), caption: 'Paid to ask' }),
  304: () => ({ svg: repPlaceholder(), caption: 'Around the campaign' }),
  400: () => chapterMap(3),
  401: () => ({ svg: row(['Defense', 'Health', 'Roads', 'Schools'], -1), caption: 'The yearly budget' }),
  402: () => ({ svg: box('Deadline', false), caption: 'When time runs out' }),
  404: () => ({ svg: repPlaceholder(), caption: 'The last shutdown' }),
  500: () => chapterMap(4),
  501: () => ({ svg: row(['Congress', 'President', 'Override'], 1), caption: 'Veto and override' }),
  502: () => ({ svg: row(['Courts', 'Congress', 'Agencies'], 1), caption: 'Checks both ways' }),
  504: () => ({ svg: repPlaceholder(), caption: 'Vetoes and overrides' }),
  600: () => chapterMap(5),
  601: () => ({ svg: row(['Legislature', 'Governor', 'Courts'], 0), caption: 'Your state' }),
  602: () => ({ svg: row(['City', 'County', 'Schools'], -1), caption: 'Your town' }),
  604: () => ({ svg: repPlaceholder(), caption: 'Your state and town' }),
  700: () => chapterMap(6),
  701: () => ({ svg: `<line x1="40" y1="150" x2="320" y2="150" stroke="var(--mid)"/>` + [0, 1].map((i) => `<circle cx="${i ? 250 : 110}" cy="100" r="18" fill="${i ? INK : MID}"/>`).join(''), caption: 'Further apart' }),
  702: () => ({ svg: row(['For', 'Against'], -1), caption: 'Evidence on every side' }),
  704: () => ({ svg: repPlaceholder(), caption: "Your state's rules" }),
  800: () => ({ svg: repPlaceholder(), caption: 'The verdict' }),
};

const LEVEL_TITLES = ['The parts and steps', 'Rules and numbers', 'Procedure and strategy', 'Incentives', 'Evidence', 'Analysis'];
for (let q = 0; q < 6; q++) {
  const base = 1020 + q * 10;
  READING_PICTURES[base] = () => ({ svg: ladder(q + 1), caption: LEVEL_TITLES[q] });
}

// A step with a toy that has not been ported yet: a dashed frame, so the gap is visible.
export const NOT_YET: PicFn = () => ({ svg: box('Toy being ported', true), caption: 'Toy being ported (PLACEHOLDER)' });
