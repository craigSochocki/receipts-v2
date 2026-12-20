import { createHash } from 'node:crypto';
import { describe, expect, test } from 'vitest';
import { handle, type Env } from './[[path]]';
import { resolve, shardKeys } from './resolve';

const sha = (text: string) => createHash('sha256').update(text).digest('hex');

const MEMBER = JSON.stringify({ schema: 'member/1', candidate_id: 'H6XX01001' });
const STORY = JSON.stringify({ schema: 'story/1' });
const MEMBERS_SHARD = JSON.stringify({ 'members/H6XX01001.json': sha(MEMBER) });
const STORY_SHARD = JSON.stringify({ 'story.json': sha(STORY) });
const ROOT = JSON.stringify({
  snapshot: '2026-12-07',
  filed_thru: '2026-03-31',
  shards: { 'members-XX': sha(MEMBERS_SHARD), story: sha(STORY_SHARD) },
  archive: {},
});

type Objects = Record<string, string>;

const SNAPSHOT: Objects = {
  'latest.json': JSON.stringify({ snapshot: '2026-12-07' }),
  'snapshots/2026-12-07.json': ROOT,
  [`blobs/${sha(MEMBERS_SHARD)}.json`]: MEMBERS_SHARD,
  [`blobs/${sha(STORY_SHARD)}.json`]: STORY_SHARD,
  [`blobs/${sha(MEMBER)}.json`]: MEMBER,
  [`blobs/${sha(STORY)}.json`]: STORY,
};

function fake(objects: Objects, extra: Record<string, unknown> = {}) {
  return {
    async get(key: string) {
      return key in objects ? objects[key] : null;
    },
    ...extra,
  };
}

function env(objects: Objects, extra: Record<string, unknown> = {}): Env {
  return {
    RECEIPTS_DATA: {
      async get(key: string) {
        return key in objects ? { text: async () => objects[key] } : null;
      },
      ...extra,
    },
  };
}

const get = (path: string, init?: RequestInit) => new Request(`https://receipts.test${path}`, init);

describe('resolve', () => {
  test('resolves a path through root, shard and blob', async () => {
    expect(await resolve(fake(SNAPSHOT), '2026-12-07', 'members/H6XX01001.json')).toBe(`blobs/${sha(MEMBER)}.json`);
  });

  test('a path missing from its shard resolves to nothing', async () => {
    expect(await resolve(fake(SNAPSHOT), '2026-12-07', 'members/H6XX09009.json')).toBeNull();
  });

  test('picks the most specific shard the root has', async () => {
    const district = JSON.stringify({ 'members/H6XX01001.json': sha(MEMBER) });
    const root = JSON.stringify({ shards: { 'members-XX-01': sha(district) } });
    const objects = { 'snapshots/2026-12-08.json': root, [`blobs/${sha(district)}.json`]: district };
    expect(await resolve(fake(objects), '2026-12-08', 'members/H6XX01001.json')).toBe(`blobs/${sha(MEMBER)}.json`);
  });

  test('shard keys match the pipeline', () => {
    expect(shardKeys('members/H6TX07123.json')?.[0]).toBe('members-TX');
    expect(shardKeys('ledger/H6TX07123/C00123456-1234567-1.json')?.[0]).toBe('ledger-TX');
    expect(shardKeys('members/S4VT00033.json')).toEqual(['members-VT', 'members-VT-00', 'members-VT-00-S4VT00033']);
    expect(shardKeys('ledger/S4VT00033/C00411330-1234567-1.json')?.[0]).toBe('ledger-VT');
    expect(shardKeys('donors/C00123456.json')?.[0]).toBe('donors-56');
    expect(shardKeys('story.json')).toEqual(['story']);
    expect(shardKeys('member-votes/S4VT00033.json')).toEqual([
      'member-votes-VT',
      'member-votes-VT-00',
      'member-votes-VT-00-S4VT00033',
    ]);
    expect(shardKeys('profiles/H6TX07123.json')).toEqual(['profiles-TX', 'profiles-TX-07', 'profiles-TX-07-H6TX07123']);
    expect(shardKeys('roll-calls.json')).toEqual(['roll-calls']);
    expect(shardKeys('verdict.json')).toEqual(['verdict']);
    expect(shardKeys('review.json')).toEqual(['review']);
    expect(shardKeys('explainers.json')).toEqual(['explainers']);
    expect(shardKeys('preview.json')).toEqual(['preview']);
    expect(shardKeys('votes.json')).toEqual(['votes']);
    expect(shardKeys('explore.json')).toEqual(['explore']);
    expect(shardKeys('donors.json')).toEqual(['donor-index']);
    expect(shardKeys('ask-samples.json')).toEqual(['ask-samples']);
    expect(shardKeys('blobs/abc.json')).toBeNull();
  });
});

describe('the /data function', () => {
  test('serves a screen file with long cache headers and its hash as ETag', async () => {
    const response = await handle(get('/data/2026-12-07/members/H6XX01001.json'), env(SNAPSHOT));
    expect(response.status).toBe(200);
    expect(await response.text()).toBe(MEMBER);
    expect(response.headers.get('Cache-Control')).toBe('public, max-age=31536000, immutable');
    expect(response.headers.get('ETag')).toBe(`"${sha(MEMBER)}"`);
  });

  test('latest is cached briefly', async () => {
    const response = await handle(get('/data/latest'), env(SNAPSHOT));
    expect(await response.json()).toEqual({ snapshot: '2026-12-07' });
    expect(response.headers.get('Cache-Control')).toBe('public, max-age=300');
  });

  test('unknown snapshot is 404, never latest', async () => {
    expect((await handle(get('/data/2026-01-01/story.json'), env(SNAPSHOT))).status).toBe(404);
  });

  test.each(['../latest.json', 'members/../../x', 'blobs/abc', 'story.json?x=1', 'members%2FH6XX01001.json'])(
    'refuses %s',
    async (path) => {
      expect((await handle(get(`/data/2026-12-07/${path}`), env(SNAPSHOT))).status).toBe(404);
    },
  );

  test('never writes', async () => {
    const refuse = () => {
      throw new Error('write');
    };
    const response = await handle(get('/data/2026-12-07/story.json'), env(SNAPSHOT, { put: refuse, delete: refuse }));
    expect(response.status).toBe(200);
  });

  test('POST is 405', async () => {
    expect((await handle(get('/data/latest', { method: 'POST' }), env(SNAPSHOT))).status).toBe(405);
  });

  test('HEAD has headers and no body', async () => {
    const response = await handle(get('/data/2026-12-07/story.json', { method: 'HEAD' }), env(SNAPSHOT));
    expect(response.status).toBe(200);
    expect(response.headers.get('ETag')).toBe(`"${sha(STORY)}"`);
    expect(await response.text()).toBe('');
  });

  test('a matching ETag gets 304', async () => {
    const headers = { 'If-None-Match': `"${sha(STORY)}"` };
    expect((await handle(get('/data/2026-12-07/story.json', { headers }), env(SNAPSHOT))).status).toBe(304);
  });

  test('/data itself falls through to the data sources page', async () => {
    const page = new Response('data page');
    expect(await handle(get('/data'), env(SNAPSHOT), async () => page)).toBe(page);
  });
});
