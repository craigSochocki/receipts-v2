import { describe, expect, test } from 'vitest';
import {
  batchTargets, canBatchApprove, entryGroup, groupCounts, isWaiting, mergeQueue, renderBatchBar,
  renderBatchConfirm, renderCard, renderChips, renderDone, renderQueueCard, renderQueueDecided,
  renderSaved, waiting,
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

const noBill: ReviewItem = {
  ...letter,
  item_id: 'statement:placeholder-7',
  item_kind: 'statement',
  source_url: null,
  exact_text: 'I will vote to protect the program, whatever it takes.',
  bill_key: null,
  bill_title: null,
  bill_summary: null,
  proposed_side: null,
  match_type: 'no_bill_named',
  reasoning: 'A promise, but it names no bill.',
};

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

  test('the face is the identity and the proposal; the long read folds into Details, nothing dropped', () => {
    const html = renderCard(letter, 3, '2026-12-02');
    expect(html).toContain('Funder letter · <b>Placeholder Act of 2026</b> (119-hr-9999) · proposed 12/02/2026');
    expect(html.indexOf('Proposed: <b>AGAINST</b>')).toBeLessThan(html.indexOf('<details'));
    expect(html).toContain('<summary>Details</summary>');
    expect(html.indexOf('We urge you to oppose H.R. 9999')).toBeGreaterThan(html.indexOf('<details'));
    expect(html.indexOf('Placeholder summary.')).toBeGreaterThan(html.indexOf('<details'));
    expect(html.indexOf('Why the AI matched it: Names H.R. 9999 and asks for a No.')).toBeGreaterThan(html.indexOf('<details'));
  });

  test('a promise that names no bill puts its own words on the face, with no empty slots', () => {
    const html = renderCard(noBill, 200, '2026-12-14');
    expect(html).toContain('Candidate statement · proposed 12/02/2026');
    expect(html).toContain('Proposed: A promise that names no bill yet');
    expect(html).not.toContain('<b>—</b>');
    expect(html.indexOf('I will vote to protect the program')).toBeLessThan(html.indexOf('<details'));
    const folded = html.slice(html.indexOf('<details'));
    expect(folded).not.toContain('I will vote to protect the program');
    expect(folded).toContain('link hidden until the call');
    expect(folded).toContain('Why the AI matched it: A promise, but it names no bill.');
    expect(html).toContain('data-decision="approved">Approve</button>');
  });

  test('a card for an item with a bill renders exactly as before', () => {
    expect(renderCard(letter, 275, '2026-12-02')).toBe([
      '<p class="receipt-row"><span>Review queue</span><span>275 waiting</span></p>',
      '<div class="receipt-rule"></div>',
      '<article class="review-card" data-item="funder_letter:placeholder-2">',
      '<p class="receipt-about">Funder letter · <b>Placeholder Act of 2026</b> (119-hr-9999) · proposed 12/02/2026</p>',
      '<p class="review-proposal">Proposed: <b>AGAINST</b> · Named the bill</p>',
      '<details class="review-details"><summary>Details</summary>',
      '<blockquote>We urge you to oppose H.R. 9999 &#60;now&#62;.</blockquote>',
      '<p class="receipt-about"><a href="https://placeholdertrade.example/letters/hr9999" rel="nofollow noopener">Placeholder Trade Group</a> · said 02/10/2026</p>',
      '<p class="review-bill">Placeholder summary.</p>',
      '<p class="receipt-about">Why the AI matched it: Names H.R. 9999 and asks for a No.</p>',
      '</details>',
      '<label class="review-reason">Your reason (optional)<textarea name="reason" rows="2"></textarea></label>',
      '<div class="review-actions">',
      '<button type="button" class="review-approve" data-decision="approved">Approve</button>',
      '<button type="button" class="review-reject" data-decision="rejected">Reject</button>',
      '</div>',
      '<p class="review-status" role="status"></p>',
      '</article>',
      '<div class="receipt-rule"></div>',
      '<p class="receipt-row"><span>Names and parties hidden</span><span>Proposed thru 12/02/2026</span></p>',
    ].join('\n'));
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
const correctionItem: QueueItemView = {
  ...heldItem,
  item_id: `plain_english_fix:119-hr-9999:${HASH.slice(0, 8)}:1`,
  kind: 'correction',
  attempt: 1,
  reasoning: 'The first try failed a gate; this is the guided regeneration.',
  first_filed_at: '2026-12-05T07:05:00Z',
};
const publishedEntries: ExplainersScreen['entries'] = {
  '119-hr-9999': {
    status: 'published',
    plain_english: 'The published words.',
    if_it_passes: 'If it passes: published things.',
    short_line: 'Published, in plain words.',
    question: null,
    note: null,
    source: 'CRS summary',
    source_hash: HASH,
  },
};
const asEntry = (entry: MergedEntry): Extract<MergedEntry, { source: 'queue' }> =>
  entry as Extract<MergedEntry, { source: 'queue' }>;

describe('mergeQueue', () => {
  const ids = (merged: MergedEntry[]) => merged.map((entry) => entry.item.item_id);

  test('merges both sources into the priority order, each tier keeping its filed order', () => {
    const later = { ...letter, item_id: 'poll:placeholder-3', item_kind: 'poll', proposed_on: '2026-12-03' };
    const merged = mergeQueue(screen([later, letter]), [], [heldItem], null);
    expect(ids(merged)).toEqual([heldItem.item_id, letter.item_id, later.item_id]);
  });

  test('waiting work runs flags, corrections, held, then the dbt proposals — filed dates do not cross tiers', () => {
    const merged = mergeQueue(screen([letter]), [], [heldItem, correctionItem, flagItem], publishedEntries);
    expect(ids(merged)).toEqual([flagItem.item_id, correctionItem.item_id, heldItem.item_id, letter.item_id]);
  });

  test('flags order by flag count first, then filed date', () => {
    const louder: QueueItemView = {
      ...flagItem, item_id: 'plain_english_flag:119-hr-9998:aaaaaaaa', bill_key: '119-hr-9998',
      flag_count: 7, first_filed_at: '2026-12-06T07:05:00Z',
    };
    const earlier: QueueItemView = {
      ...flagItem, item_id: 'plain_english_flag:119-hr-9997:aaaaaaaa', bill_key: '119-hr-9997',
      first_filed_at: '2026-12-03T07:05:00Z',
    };
    const entries: ExplainersScreen['entries'] = {
      ...publishedEntries,
      '119-hr-9998': { ...publishedEntries['119-hr-9999'] },
      '119-hr-9997': { ...publishedEntries['119-hr-9999'] },
    };
    expect(ids(mergeQueue(screen([]), [], [flagItem, louder], entries))).toEqual([louder.item_id, flagItem.item_id]);
    expect(ids(mergeQueue(screen([]), [], [flagItem, earlier], entries))).toEqual([earlier.item_id, flagItem.item_id]);
  });

  test('a decided queue item lists after the waiting work, however early it was filed', () => {
    const decided = {
      ...heldItem, item_id: 'plain_english:119-hr-9996:aaaaaaaa', bill_key: '119-hr-9996',
      status: 'decided' as const, decision: 'approved' as const, first_filed_at: '2026-12-01T07:05:00Z',
    };
    const merged = mergeQueue(screen([letter]), [], [decided], null);
    expect(ids(merged)).toEqual([letter.item_id, decided.item_id]);
    expect(isWaiting(merged[1])).toBe(false);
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

  test('a flag on a massive rendering carries the pieces readers saw', () => {
    const entries: ExplainersScreen['entries'] = {
      '119-hr-9999': {
        status: 'published',
        plain_english: 'A package law.',
        if_it_passes: 'If it passes: the pieces take effect.',
        short_line: 'A package, in plain words.',
        main_pieces: ['The tax piece.', 'The Medicaid piece.'],
        question: null,
        note: null,
        source: 'CRS summary',
        source_hash: HASH,
      },
    };
    const merged = mergeQueue(screen([]), [], [flagItem], entries);
    expect(asEntry(merged[0]).rendering).toContain('The Medicaid piece.');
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

  test('a massive rendering shows its pieces on the card face', () => {
    const massiveHeld = {
      ...heldItem,
      item_id: 'plain_english:119-hr-9998:aaaaaaaa',
      rendering: JSON.stringify({
        plain_english: 'A package law.',
        if_it_passes: 'If it passes: the pieces take effect.',
        short_line: 'A package, in plain words.',
        main_pieces: ['The tax piece.', 'The Medicaid piece.'],
      }),
    };
    const html = renderQueueCard(asEntry(mergeQueue(screen([]), [], [massiveHeld], null)[0]), 1, null);
    expect(html).toContain('<li>The tax piece.</li>');
    expect(html).toContain('<li>The Medicaid piece.</li>');
    expect(html.indexOf('The tax piece.')).toBeLessThan(html.indexOf('<details'));
  });

  test('a flag card shows the count and the published words, and says what reject does', () => {
    const html = renderQueueCard(asEntry(mergeQueue(screen([]), [], [flagItem], publishedEntries)[0]), 1, null);
    expect(html).toContain('Flagged by readers · 3 flags');
    expect(html).toContain('The published words.');
    expect(html).toContain('Reject alone = dismiss');
    expect(html).not.toContain('(119-hr-9999)<br');
  });

  test('a held card says a bare reject retires it', () => {
    expect(renderQueueCard(entry, 1, null)).toContain('Reject alone = retire');
  });

  test('the face is the short line and the plain words; the rest folds into Details, nothing dropped', () => {
    const html = renderQueueCard(entry, 4, '2026-12-02');
    expect(html).toContain('Held · <b>Placeholder Act of 2026</b> (119-hr-9999)');
    expect(html.indexOf('A very long short line.')).toBeLessThan(html.indexOf('<details'));
    expect(html.indexOf('In plain words.')).toBeLessThan(html.indexOf('<details'));
    expect(html.indexOf('If it passes: things.')).toBeGreaterThan(html.indexOf('<details'));
    expect(html.indexOf('Held unpublished at generation')).toBeGreaterThan(html.indexOf('<details'));
    expect(html.indexOf('It does placeholder things.')).toBeGreaterThan(html.indexOf('<details'));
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

describe('groups, chips and batch calls', () => {
  const merged = () =>
    mergeQueue(screen([letter, statement]), [], [heldItem, correctionItem, flagItem], publishedEntries);
  const byKey = (list: MergedEntry[], key: string) => list.find((entry) => entryGroup(entry).key === key) as MergedEntry;

  test('counts the waiting items of each group, in tier order, dbt kinds in list order', () => {
    expect(groupCounts(merged()).map(({ group, waiting: count }) => [group.key, count])).toEqual([
      ['queue:flag', 1],
      ['queue:correction', 1],
      ['queue:held', 1],
      ['dbt:funder_letter', 1],
      ['dbt:statement', 1],
    ]);
  });

  test('a decided queue item is present in its group but not counted as waiting', () => {
    const decided = { ...heldItem, status: 'decided' as const, decision: 'approved' as const };
    const counts = groupCounts(mergeQueue(screen([]), [], [decided], null));
    expect(counts).toEqual([{ group: { key: 'queue:held', label: 'Held items', tier: 3 }, waiting: 0 }]);
  });

  test('chips carry the live counts and mark the picked one', () => {
    const list = merged();
    const all = renderChips(list, 'all');
    expect(all).toContain('data-filter="all" aria-pressed="true">All · 5</button>');
    expect(all).toContain('data-filter="queue:flag" aria-pressed="false">Flags · 1</button>');
    expect(all).toContain('data-filter="dbt:funder_letter" aria-pressed="false">Funder letter · 1</button>');
    const picked = renderChips(list, 'queue:held');
    expect(picked).toContain('data-filter="queue:held" aria-pressed="true">Held items · 1</button>');
    expect(picked).toContain('data-filter="all" aria-pressed="false"');
  });

  test('the batch bar offers Approve all only to dbt groups; every group can retire', () => {
    const html = renderBatchBar(merged(), 'all');
    expect(html).toContain('data-batch="approved" data-group="dbt:funder_letter"');
    expect(html).toContain('data-batch="approved" data-group="dbt:statement"');
    expect(html).toContain('data-batch="rejected" data-group="queue:flag"');
    expect(html).toContain('data-batch="rejected" data-group="queue:held"');
    expect(html).not.toContain('data-batch="approved" data-group="queue:');
    expect(html).toContain('review-batch-status');
  });

  test('a picked chip narrows the batch bar to that group alone', () => {
    const html = renderBatchBar(merged(), 'queue:held');
    expect(html).toContain('Held items · 1');
    expect(html).not.toContain('Funder letter');
    expect(html).not.toContain('data-batch="approved"');
  });

  test('batch targets are the waiting items of the group, and only dbt groups may approve in batch', () => {
    const list = merged();
    expect(batchTargets(list, 'dbt:funder_letter').map((entry) => entry.item.item_id)).toEqual([letter.item_id]);
    expect(batchTargets(list, 'queue:flag').map((entry) => entry.item.item_id)).toEqual([flagItem.item_id]);
    expect(canBatchApprove(entryGroup(byKey(list, 'dbt:funder_letter')))).toBe(true);
    expect(canBatchApprove(entryGroup(byKey(list, 'queue:held')))).toBe(false);
    expect(canBatchApprove(entryGroup(byKey(list, 'queue:flag')))).toBe(false);
  });

  test('the confirm step names the count and the group', () => {
    const list = merged();
    expect(renderBatchConfirm(entryGroup(byKey(list, 'dbt:funder_letter')), 12, 'approved')).toContain(
      'Approve all 12 Funder letter items?',
    );
    expect(renderBatchConfirm(entryGroup(byKey(list, 'queue:held')), 3, 'rejected')).toContain(
      'Retire all 3 Held items?',
    );
    expect(renderBatchConfirm(entryGroup(byKey(list, 'queue:flag')), 2, 'rejected')).toContain('Retire all 2 Flags?');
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
