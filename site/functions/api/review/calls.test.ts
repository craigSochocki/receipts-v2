import { readFileSync } from 'node:fs';
import { DatabaseSync } from 'node:sqlite';
import { beforeEach, describe, expect, test } from 'vitest';
import { checkAccess, teamHost } from './access';
import { calendarDay, listCalls, saveCall, SCHEMA, undoCall, type CallsDB, type Statement } from './calls';

// D1's binding shape over an in-memory SQLite file.
function memoryDB(): CallsDB {
  const sqlite = new DatabaseSync(':memory:');
  const statement = (sql: string, values: unknown[] = []): Statement => ({
    bind: (...next) => statement(sql, next),
    all: async () => ({ results: sqlite.prepare(sql).all(...(values as never[])) as Record<string, unknown>[] }),
    run: async () => {
      const { changes, lastInsertRowid } = sqlite.prepare(sql).run(...(values as never[]));
      return { meta: { changes: Number(changes), last_row_id: Number(lastInsertRowid) } };
    },
  });
  return { prepare: (sql) => statement(sql), exec: async (sql) => sqlite.exec(sql) };
}

// A placeholder proposal, not a real record.
const item = {
  item_id: 'statement:placeholder-1',
  item_kind: 'statement',
  bill_key: null,
  proposed_side: 'for',
  match_type: 'no_bill_named',
};
const now = new Date('2026-12-15T04:30:00Z');

let db: CallsDB;
beforeEach(async () => {
  db = memoryDB();
  await db.exec(SCHEMA);
});

describe('saveCall', () => {
  test('saves a call with an optional reason and the day in Michigan', async () => {
    const result = await saveCall(db, { item, decision: 'approved' }, now);
    expect(result).toEqual({
      saved: {
        id: 1,
        item_id: 'statement:placeholder-1',
        proposed_bill_key: '',
        proposed_side: 'for',
        match_type: 'no_bill_named',
        decision: 'approved',
      },
    });
    expect(calendarDay(now)).toBe('2026-12-14');
  });

  test('stores the decision the exporter and dbt expect', async () => {
    const expected = JSON.parse(
      readFileSync(new URL('../../../../pipeline/tests/fixtures/review_decision.json', import.meta.url), 'utf8'),
    );
    const letter = {
      item_id: 'funder_letter:placeholder-2', item_kind: 'funder_letter', bill_key: '119-hr-9999',
      proposed_side: 'against', match_type: 'named_the_bill',
    };
    await saveCall(db, { item: letter, decision: 'approved', reason: 'Names the bill; asks for a No.' }, now);
    const { results } = await db.prepare('SELECT * FROM review_calls').all();
    expect(results).toEqual([{ id: 1, ...expected, decided_at: now.toISOString(), copied_at: null }]);
  });

  test('a second press replaces the first', async () => {
    await saveCall(db, { item, decision: 'approved' }, now);
    await saveCall(db, { item, decision: 'rejected', reason: 'Too vague.' }, now);
    const calls = await listCalls(db, now);
    expect(calls.map((call) => call.decision)).toEqual(['rejected']);
  });

  test('refuses anything but approved or rejected, and a missing item', async () => {
    expect(await saveCall(db, { item, decision: 'maybe' }, now)).toHaveProperty('error');
    expect(await saveCall(db, { decision: 'approved' }, now)).toHaveProperty('error');
    expect(await saveCall(db, null, now)).toHaveProperty('error');
  });
});

describe('undoCall', () => {
  test('undoes a fresh call', async () => {
    const result = await saveCall(db, { item, decision: 'approved' }, now);
    const id = 'saved' in result ? result.saved.id : 0;
    expect(await undoCall(db, id, new Date(now.getTime() + 9_000))).toBe(true);
    expect(await listCalls(db, now)).toEqual([]);
  });

  test('leaves a call that is too old or already copied', async () => {
    await saveCall(db, { item, decision: 'approved' }, now);
    expect(await undoCall(db, 1, new Date(now.getTime() + 60_000))).toBe(false);
    await saveCall(db, { item: { ...item, item_id: 'statement:placeholder-2' }, decision: 'approved' }, now);
    await db.exec("UPDATE review_calls SET copied_at = '2026-12-15'");
    expect(await undoCall(db, 2, now)).toBe(false);
  });
});

describe('checkAccess', () => {
  const request = (token?: string) =>
    new Request('https://receipts-v2.pages.dev/api/review/calls', {
      headers: token ? { 'Cf-Access-Jwt-Assertion': token } : {},
    });
  const env = { ACCESS_TEAM_DOMAIN: 'placeholder.cloudflareaccess.com', ACCESS_AUD: 'placeholder-aud' };
  const b64 = (value: object | Uint8Array) =>
    Buffer.from(value instanceof Uint8Array ? value : JSON.stringify(value)).toString('base64url');

  async function signedToken(claims: object) {
    const pair = (await crypto.subtle.generateKey(
      { name: 'RSASSA-PKCS1-v1_5', modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: 'SHA-256' },
      true,
      ['sign', 'verify'],
    )) as CryptoKeyPair;
    const head = b64({ alg: 'RS256', kid: 'k1' });
    const body = b64(claims);
    const signature = await crypto.subtle.sign('RSASSA-PKCS1-v1_5', pair.privateKey, new TextEncoder().encode(`${head}.${body}`));
    const jwk = { ...(await crypto.subtle.exportKey('jwk', pair.publicKey)), kid: 'k1' };
    return { token: `${head}.${body}.${b64(new Uint8Array(signature))}`, keys: async () => ({ keys: [jwk] }) };
  }

  const claims = {
    aud: ['placeholder-aud'],
    iss: 'https://placeholder.cloudflareaccess.com',
    exp: now.getTime() / 1000 + 600,
    email: 'reviewer@placeholder.example',
  };

  test('fails closed when Access is not set up', async () => {
    expect(await checkAccess(request('a.b.c'), {}, now)).toMatchObject({ ok: false, status: 503 });
  });

  test('refuses a request with no token', async () => {
    expect(await checkAccess(request(), env, now)).toMatchObject({ ok: false, status: 401 });
  });

  test('accepts a signed token for this application', async () => {
    const { token, keys } = await signedToken(claims);
    expect(await checkAccess(request(token), env, now, keys)).toEqual({ ok: true, email: 'reviewer@placeholder.example' });
  });

  test('reads the team domain however it was typed, and the token from the Access cookie', async () => {
    expect(teamHost('https://Placeholder.cloudflareaccess.com/')).toBe('placeholder.cloudflareaccess.com');
    expect(teamHost('placeholder')).toBe('placeholder.cloudflareaccess.com');
    const { token, keys } = await signedToken(claims);
    const withCookie = new Request('https://receipts-v2.pages.dev/api/review/calls', {
      headers: { Cookie: `other=1; CF_Authorization=${token}` },
    });
    const typedAsUrl = { ...env, ACCESS_TEAM_DOMAIN: 'https://placeholder.cloudflareaccess.com/' };
    expect(await checkAccess(withCookie, typedAsUrl, now, keys)).toMatchObject({ ok: true });
  });

  test('refuses a token for another application, an expired one, or a forged one', async () => {
    const other = await signedToken({ ...claims, aud: ['other-aud'] });
    expect(await checkAccess(request(other.token), env, now, other.keys)).toMatchObject({
      ok: false,
      reason: "Access check failed: the token's audience doesn't match ACCESS_AUD.",
    });
    const expired = await signedToken({ ...claims, exp: now.getTime() / 1000 - 1 });
    expect(await checkAccess(request(expired.token), env, now, expired.keys)).toMatchObject({ ok: false });
    const real = await signedToken(claims);
    const forged = await signedToken(claims);
    expect(await checkAccess(request(forged.token), env, now, real.keys)).toMatchObject({ ok: false });
  });
});
