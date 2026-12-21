import { DatabaseSync } from 'node:sqlite';
import { beforeEach, describe, expect, test } from 'vitest';
import type { CallsDB, Statement } from '../review/calls';
import { fileFlag, FLAG_SCHEMA, flagConfigured, ipHash, onRequest, verifyTurnstile, type FlagEnv, type VerifyFetch } from './flag';

// D1's binding shape over an in-memory SQLite file (the calls.test.ts mold).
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

const now = new Date('2026-12-21T15:00:00Z');
const HASH = 'a'.repeat(64);
const env: FlagEnv = {
  RECEIPTS_DB: undefined as unknown as CallsDB, // replaced in beforeEach
  TURNSTILE_SITE_KEY: 'placeholder-site-key',
  TURNSTILE_SECRET_KEY: 'placeholder-secret',
  IP_HASH_SALT: 'placeholder-salt',
};
const passing: VerifyFetch = async () => ({ ok: true, json: async () => ({ success: true }) });
const failing: VerifyFetch = async () => ({ ok: true, json: async () => ({ success: false }) });
const good = { bill_key: '119-hr-9999', source_hash: HASH, turnstile_token: 'placeholder-token' };

let db: CallsDB;
beforeEach(async () => {
  db = memoryDB();
  await db.exec(FLAG_SCHEMA);
  env.RECEIPTS_DB = db;
});

async function flagRows() {
  const { results } = await db.prepare('SELECT * FROM explainer_flags').all();
  return results;
}

describe('fileFlag', () => {
  test('a well-formed, verified flag is a 202 and one inbox row, the IP hashed', async () => {
    expect(await fileFlag(db, good, env, '203.0.113.7', now, passing)).toEqual({ status: 202 });
    const rows = await flagRows();
    expect(rows).toHaveLength(1);
    expect(rows[0]).toMatchObject({ bill_key: '119-hr-9999', source_hash: HASH, filed_at: now.toISOString() });
    expect(rows[0].ip_hash).toBe(await ipHash('203.0.113.7', 'placeholder-salt'));
    expect(JSON.stringify(rows[0])).not.toContain('203.0.113.7');
  });

  test('any well-formed pair is accepted — validity is absorb’s call, not the endpoint’s', async () => {
    const unknown = { bill_key: '119-s-4242', source_hash: 'b'.repeat(64), turnstile_token: 'placeholder-token' };
    expect(await fileFlag(db, unknown, env, '203.0.113.7', now, passing)).toEqual({ status: 202 });
    expect(await flagRows()).toHaveLength(1);
  });

  test('a failed or missing Turnstile token writes nothing', async () => {
    expect(await fileFlag(db, good, env, '203.0.113.7', now, failing)).toMatchObject({ status: 403 });
    expect(await fileFlag(db, { ...good, turnstile_token: '' }, env, '203.0.113.7', now, passing))
      .toMatchObject({ status: 403 });
    expect(await flagRows()).toEqual([]);
  });

  test('unconfigured — no secret, no site key, no salt — refuses and writes nothing', async () => {
    for (const missing of ['TURNSTILE_SECRET_KEY', 'TURNSTILE_SITE_KEY', 'IP_HASH_SALT'] as const) {
      const partial = { ...env, [missing]: undefined };
      expect(flagConfigured(partial)).toBe(false);
      expect(await fileFlag(db, good, partial, '203.0.113.7', now, passing)).toMatchObject({ status: 503 });
    }
    expect(await flagRows()).toEqual([]);
  });

  test('malformed shapes are refused before any verification or write', async () => {
    const bad = [
      { ...good, bill_key: 'not-a-bill' },
      { ...good, bill_key: '119-hr-9999; DROP TABLE' },
      { ...good, source_hash: 'xyz' },
      { ...good, source_hash: 'A'.repeat(64) },
      null,
      {},
    ];
    for (const input of bad) {
      expect(await fileFlag(db, input, env, '203.0.113.7', now, passing)).toMatchObject({ status: 400 });
    }
    expect(await fileFlag(db, { ...good, turnstile_token: 42 }, env, '203.0.113.7', now, passing))
      .toMatchObject({ status: 403 });
    expect(await flagRows()).toEqual([]);
  });
});

describe('verifyTurnstile', () => {
  test('passes only on an ok response with success true', async () => {
    expect(await verifyTurnstile('t', 's', passing)).toBe(true);
    expect(await verifyTurnstile('t', 's', failing)).toBe(false);
    expect(await verifyTurnstile('t', 's', async () => ({ ok: false, json: async () => ({ success: true }) }))).toBe(false);
    expect(await verifyTurnstile('t', 's', async () => { throw new Error('down'); })).toBe(false);
  });
});

describe('onRequest', () => {
  test('GET hands the card button its site key, and 503s while unconfigured', async () => {
    const configured = await onRequest({ request: new Request('https://receipts.example/api/explainers/flag'), env });
    expect(configured.status).toBe(200);
    expect(await configured.json()).toEqual({ site_key: 'placeholder-site-key' });
    const bare = await onRequest({
      request: new Request('https://receipts.example/api/explainers/flag'),
      env: { RECEIPTS_DB: db },
    });
    expect(bare.status).toBe(503);
  });
});
