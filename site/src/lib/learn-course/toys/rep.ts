// Find your rep (step 105). PLACEHOLDER: there is no zip-to-district data yet (HANDOFF), so any 5-digit
// zip lights a sample House dot, and the state comes from a rough first-three-digits table, ported from
// the prototype. The real page looks up the rep and both senators.

export interface RepState {
  zip: string | null;
  repIdx: number | null;
  st: string | null;
}

export const START: RepState = { zip: null, repIdx: null, st: null };

// Zip prefix where each state's range starts. An entry with no state is a gap (military mail, territories).
const ZIP_STARTS = '005NY,006,010MA,028RI,030NH,039ME,050VT,055MA,056VT,060CT,070NJ,090,100NY,150PA,197DE,200DC,206MD,220VA,247WV,270NC,290SC,300GA,320FL,350AL,370TN,386MS,398GA,400KY,430OH,460IN,480MI,500IA,530WI,550MN,570SD,580ND,590MT,600IL,630MO,660KS,680NE,700LA,716AR,730OK,733TX,734OK,750TX,800CO,820WY,832ID,840UT,850AZ,870NM,885TX,889NV,900CA,962,967HI,970OR,980WA,995AK'
  .split(',')
  .map((t) => [Number(t.slice(0, 3)), t.slice(3)] as const);

export function roughState(zip: string): string | null {
  const prefix = Number(zip.slice(0, 3));
  let state = '';
  for (const [start, st] of ZIP_STARTS) {
    if (prefix >= start) state = st;
    else break;
  }
  return state || null;
}

export const isZip = (value: string) => /^\d{5}$/.test(value.trim());

export function lookUp(zip: string): RepState {
  const z = zip.trim();
  return { zip: z, repIdx: Number(z) % 435, st: roughState(z) };
}

export function foundLine(s: RepState): string {
  if (!s.zip) return '';
  if (s.st === 'DC') return 'Found your rep. DC has no senators. Keep scrolling.';
  if (s.st) return `Found your rep and your 2 senators from ${s.st}. Keep scrolling.`;
  return 'Found your rep. Keep scrolling.';
}
