// Resolve a screen path in a snapshot to the blob that holds it: root, then shard, then blob.
// The shard keys mirror pipeline/publish/snapshot.py; a path the pipeline can't shard is refused.

export const SNAPSHOT_ID = /^\d{4}-\d{2}-\d{2}(\.\d+)?$/;
const HASH = /^[0-9a-f]{64}$/;

const MEMBER = /^members\/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json$/;
const MEMBER_VOTES = /^member-votes\/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json$/;
const PROFILE = /^profiles\/([HS]\d([A-Z]{2})(\d{2})\w{3})\.json$/;
const LEDGER = /^ledger\/([HS]\d([A-Z]{2})(\d{2})\w{3})\/(C\d{8})-\d+-\d+\.json$/;
const DONOR = /^donors\/C\d{5}(\d)(\d{2})\.json$/;

export interface TextStore {
  get(key: string): Promise<string | null>;
}

const SINGLE_FILES: Record<string, string> = {
  'story.json': 'story',
  'preview.json': 'preview',
  'votes.json': 'votes',
  'explore.json': 'explore',
  'donors.json': 'donor-index',
  'ask-samples.json': 'ask-samples',
  'roll-calls.json': 'roll-calls',
  'verdict.json': 'verdict',
  'upcoming.json': 'upcoming',
  'review.json': 'review',
  'explainers.json': 'explainers',
};

// Shard keys for a path, broadest first; null when the path isn't a screen file.
export function shardKeys(path: string): string[] | null {
  const single = SINGLE_FILES[path];
  if (single !== undefined) return [single];
  let match = MEMBER.exec(path);
  if (match) {
    const [, candidate, state, district] = match;
    return [`members-${state}`, `members-${state}-${district}`, `members-${state}-${district}-${candidate}`];
  }
  match = MEMBER_VOTES.exec(path);
  if (match) {
    const [, candidate, state, district] = match;
    return [
      `member-votes-${state}`,
      `member-votes-${state}-${district}`,
      `member-votes-${state}-${district}-${candidate}`,
    ];
  }
  match = PROFILE.exec(path);
  if (match) {
    const [, candidate, state, district] = match;
    return [`profiles-${state}`, `profiles-${state}-${district}`, `profiles-${state}-${district}-${candidate}`];
  }
  match = LEDGER.exec(path);
  if (match) {
    const [, candidate, state, district, committee] = match;
    const byCandidate = `ledger-${state}-${district}-${candidate}`;
    return [`ledger-${state}`, `ledger-${state}-${district}`, byCandidate, `${byCandidate}-${committee}`];
  }
  match = DONOR.exec(path);
  if (match) {
    const [, hundreds, lastTwo] = match;
    return [`donors-${lastTwo}`, `donors-${hundreds}${lastTwo}`];
  }
  return null;
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function lookup(value: unknown, key: string): unknown {
  return typeof value === 'object' && value !== null ? (value as Record<string, unknown>)[key] : undefined;
}

export async function resolve(store: TextStore, snapshotId: string, path: string): Promise<string | null> {
  const keys = shardKeys(path);
  if (!SNAPSHOT_ID.test(snapshotId) || keys === null) return null;
  const root = await store.get(`snapshots/${snapshotId}.json`);
  if (root === null) return null;
  const shards = lookup(parse(root), 'shards');
  const shardKey = [...keys].reverse().find((key) => typeof lookup(shards, key) === 'string');
  if (shardKey === undefined) return null;
  const shardHash = lookup(shards, shardKey) as string;
  if (!HASH.test(shardHash)) return null;
  const shard = await store.get(`blobs/${shardHash}.json`);
  if (shard === null) return null;
  const hash = lookup(parse(shard), path);
  return typeof hash === 'string' && HASH.test(hash) ? `blobs/${hash}.json` : null;
}
