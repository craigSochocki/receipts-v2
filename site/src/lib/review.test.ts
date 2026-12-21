import { describe, expect, test } from 'vitest';
import {
  isWaiting, mergeQueue, renderCard, renderDone, renderQueueCard, renderQueueDecided, renderSaved, waiting,
  type MergedEntry, type QueueItemView,
} from './review';
import type { ExplainersScreen, ReviewItem, ReviewScreen } from './screens.generated';

// Placeholder proposals: an invented group and bill, not real records.
const letter: ReviewItem = {
  item_id: 'funder_letter:placeholder-2',
  item_kind: 'funder_letter',
  source_name: 'Placeholder Trade Group',
  said_on: '2026-02-10',
  source_url: 'https://placeholdertrade.example/letters/hr9999',
  exact_text: 'We urge you to oppose H.R. 9999 <now>.',
  bill_key: '119-hr-9999',
  bill_title: 'Placeholder Act of 2026',
  bill_summary: 'Placeholder summary.',
  proposed_side: 'against',
  match_type: 'named_the_bill',
  reasoning: 'Names H.R. 9999 and asks for a No.',
  proposed_on: '2026-12-02',
};

const statement: ReviewItem = { ...letter, item_id: 'statement:placeholder-1', item_kind: 'statement', source_url: null };

const screen = (items: ReviewItem[]): ReviewScreen => ({ schema: 'review/1', filed_thru: '2026-12-02', items });

describe('renderCard', () => {
  test('shows one item with its text escaped, its bill, the proposed side and the count waiting', () => {
    const html = renderCard(letter, 275, '2026-12-02');
    expect(html).toContain('275 waiting');
    expect(html).toContain('We urge you to oppose H.R. 9999 &#60;now&#62;.');
    expect(html).toContain('<b>Placeholder Act of 2026</b> (119-hr-9999)');
    expect(html).toContain('Proposed: <b>AGAINST</b> · Named the bill');
    expect(html).toContain('href="https://placeholdertrade.example/letters/hr9999"');
    expect(html).toContain('Your reason (optional)');
    expect(html).toContain('data-decision="approved">Approve</button>');
    expect(html).toContain('data-decision="rejected">Reject</button>');
  });

  test('says why a hidden link is hidden', () => {
    const html = renderCard(statement, 1, null);
    expect(html).toContain('link hidden until the call');
    expect(html).not.toContain('href=');
  });

  test('labels a promise only one AI read', () => {
    expect(renderCard({ ...statement, match_type: 'no_bill_one_read' }, 1, null)).toContain('One AI read only');
  });
});

describe('waiting', () => {
  test('drops an item already called on the same proposal, and keeps one whose proposal changed', () => {
    const called = { item_id: letter.item_id, proposed_bill_key: '119-hr-9999', proposed_side: 'against', match_type: 'named_the_bill' };
    expect(waiting(screen([letter, statement]), [called])).toEqual([statement]);
    expect(waiting(screen([letter]), [{ ...called, proposed_side: 'for' }])).toEqual([letter]);
  });
});

// Placeholder queue items, as absorb's file pass would write them — not real records.
const HASH = 'a'.repeat(64);
const heldItem: QueueItemView = {
  item_id: `plain_english:119-hr-9999:${HASH.slice(0, 8)}`,
  kind: 'held',
  bill_key: '119-hr-9999',
  source_hash: HASH,
  bill_title: 'Placeholder Act of 2026',
  bill_summary: 'It does placeholder things.',
  reasoning: 'Held unpublished at generation: short_line must be one sentence of at most 20 words',
  rendering: '{"plain_english":"In plain words.","if_it_passes":"If it passes: things.","short_line":"A very long short line."}',
  flag_count: 0,
  attempt: 0,
  status: 'waiting',
  decision: null,
  decision_reason: null,
  first_filed_at: '2026-12-03T07:05:00Z',
  decided_at: null,
  absorbed_night: null,
};
const flagItem: QueueItemView = {
  ...heldItem,
  item_id: `plain_english_flag:119-hr-9999:${HASH.slice(0, 8)}`,
  kind: 'flag',
  bill_title: null,
  bill_summary: null,
  reasoning: 'Flagged by readers',
  rendering: null,
  flag_count: 3,
  first_filed_at: '2026-12-04T07:05:00Z',
};
const publishedEntries: ExplainersScreen['entries'] = {
  '119-hr-9999': {
    status: 'published',
    plain_english: 'The published words.',
    if_it_passes: 'If it passes: published things.',
    short_line: 'Published, in plain words.',
    source: 'CRS summary',
    source_hash: HASH,
  },
};
const asEntry = (entry: MergedEntry): Extract<MergedEntry, { source: 'queue' }> =>
  entry as Extract<MergedEntry, { source: 'queue' }>;

describe('mergeQueue', () => {
  test('merges both sources by filed date, each keeping its order, dbt first on a tie', () => {
    const later = { ...letter, item_id: 'poll:placeholder-3', item_kind: 'poll', proposed_on: '2026-12-03' };
    const merged = mergeQueue(screen([later, letter]), [], [heldItem], null);
    expect(merged.map((entry) => (entry.source === 'dbt' ? entry.item.item_id : entry.item.item_id))).toEqual([
      letter.item_id,
      later.item_id,
      heldItem.item_id,
    ]);
  });

  test('a dbt item already called drops out, as waiting() has always done', () => {
    const called = { item_id: letter.item_id, proposed_bill_key: '119-hr-9999', proposed_side: 'against', match_type: 'named_the_bill' };
    expect(mergeQueue(screen([letter]), [called], [], null)).toEqual([]);
  });

  test('a flag item shows the published rendering while the snapshot entry matches its hash', () => {
    const merged = mergeQueue(screen([]), [], [flagItem], publishedEntries);
    expect(merged).toHaveLength(1);
    expect(asEntry(merged[0]).rendering).toContain('The published words.');
  });

  test('a flag item hides when the snapshot moved on, holds another hash, or never loaded', () => {
    const moved = { ...publishedEntries, '119-hr-9999': { ...publishedEntries['119-hr-9999'], source_hash: 'b'.repeat(64) } };
    expect(mergeQueue(screen([]), [], [flagItem], moved)).toEqual([]);
    expect(mergeQueue(screen([]), [], [flagItem], {})).toEqual([]);
    expect(mergeQueue(screen([]), [], [flagItem], null)).toEqual([]);
    // A held item needs no snapshot entry and still files.
    expect(mergeQueue(screen([]), [], [heldItem], null)).toHaveLength(1);
  });

  test('a decided queue item stays on the list, no longer waiting', () => {
    const decided = { ...heldItem, status: 'decided' as const, decision: 'rejected' as const, decision_reason: 'Too long.' };
    const merged = mergeQueue(screen([]), [], [decided], null);
    expect(merged).toHaveLength(1);
    expect(isWaiting(merged[0])).toBe(false);
  });
});

describe('renderQueueCard', () => {
  const entry = asEntry(mergeQueue(screen([]), [], [heldItem], null)[0]);

  test('shows the rendering as its three fields, with the gate reason and the bill', () => {
    const html = renderQueueCard(entry, 4, '2026-12-02');
    expect(html).toContain('Plain-English rendering');
    expect(html).toContain('4 waiting');
    expect(html).toContain('In plain words.');
    expect(html).toContain('If it passes: things.');
    expect(html).toContain('A very long short line.');
    expect(html).toContain('Held unpublished at generation');
    expect(html).toContain('<b>Placeholder Act of 2026</b> (119-hr-9999)');
    expect(html).toContain('data-decision="approved">Approve</button>');
    expect(html).toContain('data-decision="rejected">Reject</button>');
  });

  test('has no speaker line and no proposed line — there is no speaker and no side', () => {
    const html = renderQueueCard(entry, 1, null);
    expect(html).not.toContain('Proposed:');
    expect(html).not.toContain('said ');
    expect(html).not.toContain('Why the AI matched it');
  });

  test('an answer that does not parse shows raw, in a blockquote, escaped', () => {
    const raw = { ...heldItem, item_id: 'plain_english:119-hr-9998:aaaaaaaa', rendering: 'Half a rendering <here>.' };
    const html = renderQueueCard(asEntry(mergeQueue(screen([]), [], [raw], null)[0]), 1, null);
    expect(html).toContain('<blockquote>Half a rendering &#60;here&#62;.</blockquote>');
  });

  test('a flag card shows the count and the published words, and says what reject does', () => {
    const html = renderQueueCard(asEntry(mergeQueue(screen([]), [], [flagItem], publishedEntries)[0]), 1, null);
    expect(html).toContain('Flagged by readers · 3 flags');
    expect(html).toContain('The published words.');
    expect(html).toContain('dismisses the flag');
    expect(html).not.toContain('(119-hr-9999)<br');
  });

  test('a held card says a bare reject retires it', () => {
    expect(renderQueueCard(entry, 1, null)).toContain('Reject with no reason retires it');
  });
});

describe('renderQueueDecided', () => {
  test('shows the call, its reason, and the way back', () => {
    const decided = {
      ...heldItem, status: 'decided' as const, decision: 'rejected' as const,
      decision_reason: 'Keep it to the tax-credit point only.',
    };
    const html = renderQueueDecided(asEntry(mergeQueue(screen([]), [], [decided], null)[0]), 0, null);
    expect(html).toContain('Rejected: Keep it to the tax-credit point only.');
    expect(html).toContain('applies with tonight');
    expect(html).toContain('data-queue-undo');
    expect(html).toContain('data-next');
    expect(html).not.toContain('data-decision');
  });
});

describe('renderSaved and renderDone', () => {
  test('stamps SAVED with the call and the seconds left to undo', () => {
    const html = renderSaved('rejected', 10);
    expect(html).toContain('stamp review-stamp rejected">Saved</span>');
    expect(html).toContain('Rejected.');
    expect(html).toContain('Undo (10)');
  });

  test('says so when nothing is waiting', () => {
    expect(renderDone(screen([]))).toContain('Nothing is waiting for a call.');
  });
});
