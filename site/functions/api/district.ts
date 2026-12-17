// GET /api/district?lat=..&lon=..: the House district and ZIP code at a point, for member search's "Use my location"
// (Dec 17, 2026). The browser's position goes only to the Census Bureau's geocoder, and nothing is kept.
// It answers every Congress's district layer the geocoder has, plus the ZIP code tabulation area, because the
// geocoder can lag a new Congress's maps: the page then falls back to its own ZIP-to-district files.

export const GEOCODER = 'https://geocoding.geo.census.gov/geocoder/geographies/coordinates';

const STATE_FIPS: Record<string, string> = {
  '01': 'AL', '02': 'AK', '04': 'AZ', '05': 'AR', '06': 'CA', '08': 'CO', '09': 'CT', '10': 'DE', '11': 'DC',
  '12': 'FL', '13': 'GA', '15': 'HI', '16': 'ID', '17': 'IL', '18': 'IN', '19': 'IA', '20': 'KS', '21': 'KY',
  '22': 'LA', '23': 'ME', '24': 'MD', '25': 'MA', '26': 'MI', '27': 'MN', '28': 'MS', '29': 'MO', '30': 'MT',
  '31': 'NE', '32': 'NV', '33': 'NH', '34': 'NJ', '35': 'NM', '36': 'NY', '37': 'NC', '38': 'ND', '39': 'OH',
  '40': 'OK', '41': 'OR', '42': 'PA', '44': 'RI', '45': 'SC', '46': 'SD', '47': 'TN', '48': 'TX', '49': 'UT',
  '50': 'VT', '51': 'VA', '53': 'WA', '54': 'WV', '55': 'WI', '56': 'WY', '72': 'PR',
};

export interface Located {
  districts: Record<string, string>; // Congress number -> seat id, e.g. {"119": "MI-11"}
  zip: string | null;
}

type Geography = Record<string, unknown>;

const DISTRICT_LAYER = /^(\d+)(?:st|nd|rd|th) Congressional Districts$/;

export function seatFromGeoid(geoid: unknown): string | null {
  if (typeof geoid !== 'string' || !/^\d{4}$/.test(geoid)) return null;
  const state = STATE_FIPS[geoid.slice(0, 2)];
  const district = geoid.slice(2);
  if (state === undefined || district === 'ZZ') return null;
  return `${state}-${district === '00' || district === '98' ? 'AL' : district}`;
}

export function located(geographies: Record<string, Geography[]>): Located {
  const districts: Record<string, string> = {};
  let zip: string | null = null;
  for (const [layer, found] of Object.entries(geographies)) {
    const congress = DISTRICT_LAYER.exec(layer)?.[1];
    const seat = congress === undefined ? null : seatFromGeoid(found[0]?.GEOID);
    if (congress !== undefined && seat !== null) districts[congress] = seat;
    const zcta = found[0]?.ZCTA5 ?? found[0]?.GEOID;
    if (/ZIP Code Tabulation Areas/.test(layer) && typeof zcta === 'string' && /^\d{5}$/.test(zcta)) zip = zcta;
  }
  return { districts, zip };
}

export function coordinates(url: URL): { lat: number; lon: number } | null {
  const lat = Number(url.searchParams.get('lat'));
  const lon = Number(url.searchParams.get('lon'));
  const valid = url.searchParams.has('lat') && url.searchParams.has('lon') &&
    Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180;
  // Five decimals is about a meter: as close as a district line needs, no closer.
  return valid ? { lat: Number(lat.toFixed(5)), lon: Number(lon.toFixed(5)) } : null;
}

const answer = (body: unknown, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
});

export async function onRequestGet(
  { request }: { request: Request },
  fetcher: typeof fetch = fetch,
): Promise<Response> {
  const point = coordinates(new URL(request.url));
  if (point === null) return answer({ error: 'Send lat and lon.' }, 400);
  const query = new URLSearchParams({
    x: String(point.lon), y: String(point.lat), benchmark: 'Public_AR_Current', vintage: 'Current_Current',
    layers: 'all', format: 'json',
  });
  try {
    const response = await fetcher(`${GEOCODER}?${query}`, { signal: AbortSignal.timeout(8000) });
    if (!response.ok) return answer({ error: 'The Census lookup is down.' }, 502);
    const body = (await response.json()) as { result?: { geographies?: Record<string, Geography[]> } };
    return answer(located(body.result?.geographies ?? {}));
  } catch {
    return answer({ error: 'The Census lookup is down.' }, 502);
  }
}
