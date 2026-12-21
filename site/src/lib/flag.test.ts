import { describe, expect, test } from 'vitest';
import { fetchFlagSiteKey, postFlag } from './flag';

const response = (status: number, body: unknown = {}) =>
  ({ ok: status >= 200 && status < 300, status, json: async () => body }) as Response;

describe('fetchFlagSiteKey', () => {
  test('returns the site key the endpoint hands out', async () => {
    const key = await fetchFlagSiteKey(async () => response(200, { site_key: 'placeholder-site-key' }));
    expect(key).toBe('placeholder-site-key');
  });

  test('returns null while the endpoint is unconfigured, and on any failure', async () => {
    expect(await fetchFlagSiteKey(async () => response(503, { error: 'not set up' }))).toBe(null);
    expect(await fetchFlagSiteKey(async () => response(200, {}))).toBe(null);
    expect(await fetchFlagSiteKey(async () => { throw new Error('down'); })).toBe(null);
  });
});

describe('postFlag', () => {
  test('posts the bill, the hash and the token — and nothing else — and trusts only a 202', async () => {
    const sent: { url: string; init?: RequestInit }[] = [];
    const fetchFn = async (url: string, init?: RequestInit) => {
      sent.push({ url, init });
      return response(202, { ok: true });
    };
    const target = { bill_key: '119-hr-9999', source_hash: 'a'.repeat(64) };
    expect(await postFlag(target, 'placeholder-token', fetchFn)).toBe(true);
    expect(sent[0]?.url).toBe('/api/explainers/flag');
    expect(JSON.parse(sent[0]?.init?.body as string)).toEqual({
      bill_key: '119-hr-9999',
      source_hash: 'a'.repeat(64),
      turnstile_token: 'placeholder-token',
    });
    expect(await postFlag(target, 'placeholder-token', async () => response(403))).toBe(false);
    expect(await postFlag(target, 'placeholder-token', async () => { throw new Error('down'); })).toBe(false);
  });
});
