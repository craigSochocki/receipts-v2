import { describe, expect, it } from 'vitest';
import { coordinates, GEOCODER, located, onRequestGet, seatFromGeoid } from './district';

const GEOGRAPHIES = {
  '119th Congressional Districts': [{ GEOID: '2611', CD119: '11', STATE: '26' }],
  '2020 Census ZIP Code Tabulation Areas': [{ ZCTA5: '48220', GEOID: '48220' }],
  'Counties': [{ GEOID: '26125' }],
};

describe('district lookup', () => {
  it('names seats like the member list does', () => {
    expect(seatFromGeoid('2611')).toBe('MI-11');
    expect(seatFromGeoid('0200')).toBe('AK-AL');
    expect(seatFromGeoid('1198')).toBe('DC-AL');
    expect(seatFromGeoid('26ZZ')).toBeNull();
    expect(seatFromGeoid(undefined)).toBeNull();
  });

  it('reads every Congress district layer and the ZIP code', () => {
    expect(located(GEOGRAPHIES)).toEqual({ districts: { '119': 'MI-11' }, zip: '48220' });
    expect(located({})).toEqual({ districts: {}, zip: null });
  });

  it('takes only real coordinates, rounded to five decimals', () => {
    expect(coordinates(new URL('https://x/api/district?lat=42.4605123&lon=-83.1346789'))).toEqual({ lat: 42.46051, lon: -83.13468 });
    expect(coordinates(new URL('https://x/api/district?lat=95&lon=1'))).toBeNull();
    expect(coordinates(new URL('https://x/api/district?lat=42'))).toBeNull();
  });

  it('asks the Census geocoder and answers what it found', async () => {
    let asked = '';
    const fetcher = (async (url: string) => {
      asked = url;
      return new Response(JSON.stringify({ result: { geographies: GEOGRAPHIES } }));
    }) as unknown as typeof fetch;
    const response = await onRequestGet({ request: new Request('https://x/api/district?lat=42.46&lon=-83.13') }, fetcher);
    expect(asked.startsWith(`${GEOCODER}?x=-83.13&y=42.46`)).toBe(true);
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(await response.json()).toEqual({ districts: { '119': 'MI-11' }, zip: '48220' });
  });

  it('says so when the geocoder fails, and refuses a request with no point', async () => {
    const down = (async () => new Response('', { status: 500 })) as unknown as typeof fetch;
    expect((await onRequestGet({ request: new Request('https://x/api/district?lat=1&lon=1') }, down)).status).toBe(502);
    expect((await onRequestGet({ request: new Request('https://x/api/district') }, down)).status).toBe(400);
  });
});
