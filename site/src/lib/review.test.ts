import { describe, expect, test } from 'vitest';
import {
  BULK_MINIMUM, batchTargets, canBatchApprove, entryGroup, groupCounts, isWaiting, mergeQueue, queueOutcome,
  renderBulk, renderBulkConfirm, renderCard, renderDecided, renderDone, renderQueueCard, renderSaved,
  rewriteReason, waiting,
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
  test('asks one question about the words, the bill and the side, with two answers', () => {
    const html = renderCard(letter, 275);
    expect(html).toContain('275 left');
    expect(html).toContain('<h1>Did the AI get this right?</h1>');
    expect(html).toContain('<blockquote>We urge you to oppose H.R. 9999 &#60;now&#62;.</blockquote>');
    expect(html).toContain('<b>against</b> <b>H.R. 9999 · Placeholder Act of 2026</b>. It names the bill.');
    expect(html).toContain('data-decision="approved">Yes</button>');
    expect(html).toContain('data-decision="rejected">No</button>');
  });

  test('the source, summary, AI reason and note fold under the answers, nothing dropped', () => {
    const html = renderCard(letter, 3);
    const folded = html.slice(html.indexOf('<details'));
    expect(folded).toContain('href="https://placeholdertrade.example/letters/hr9999"');
    expect(folded).toContain('Placeholder summary.');
    expect(folded).toContain('Why the AI matched it: Names H.R. 9999 and asks for a No.');
    expect(folded).toContain('Add a note (optional)');
    expect(html.indexOf('review-actions')).toBeLessThan(html.indexOf('<details'));
  });

  test('says why a hidden link is hidden', () => {
    const html = renderCard(statement, 1);
    expect(html).toContain('link hidden until the call');
    expect(html).not.toContain('href=');
  });

  test('a promise that names no bill has no empty bill slot, and says when only one AI read it', () => {
    const html = renderCard(noBill, 200);
    expect(html).toContain('I will vote to protect the program');
    expect(html).toContain('a promise that names no bill yet');
    expect(html).not.toContain('null');
    expect(renderCard({ ...noBill, match_type: 'no_bill_one_read' }, 1)).toContain('Only one AI read it.');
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
  const only = (item: QueueItemView) => asEntry(mergeQueue(screen([]), [], [item], publishedEntries)[0]);
  const card = (item: QueueItemView) => renderQueueCard(only(item), 4);
  const words = (rendering: object): QueueItemView => ({ ...heldItem, rendering: JSON.stringify(rendering) });
  const BASE = { plain_english: 'In plain words.', if_it_passes: 'If it passes: things.', short_line: 'Short line.' };

  test('asks one question and shows the words, the bill and why it is here', () => {
    const html = card(heldItem);
    expect(html).toContain('4 left');
    expect(html).toContain('<h1>Is this OK to show people?</h1>');
    expect(html).toContain('An automatic check stopped this before it went live.');
    expect(html).toContain('H.R. 9999 · Placeholder Act of 2026');
    const face = html.slice(0, html.indexOf('review-actions'));
    expect(face).toContain('A very long short line.');
    expect(face).toContain('In plain words.');
    expect(face).toContain('If it passes: things.');
    const folded = html.slice(html.indexOf('<details'));
    expect(folded).toContain('It does placeholder things.');
    expect(folded).toContain('Held unpublished at generation');
  });

  test('the question and note lead, as they do for readers; the other lines fold away', () => {
    const html = card(words({ ...BASE, headline: 'A headline', question: 'Do it?', note: 'A note.' }));
    expect(html).toContain('<p class="review-lead">Do it?</p><p>A note.</p>');
    const folded = html.slice(html.indexOf('<details'));
    expect(folded).toContain('Also shown to readers: A headline');
    expect(folded).toContain('Also shown to readers: Short line.');
  });

  test("an undo-style resolution is named by its number, not its formula title", () => {
    const title = 'Providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Placeholder Agency relating to "Placeholder Rule".';
    expect(card({ ...heldItem, bill_title: title })).toContain('<p class="review-bill">H.R. 9999</p>');
  });

  test('says so when the official summary changed', () => {
    const changed = { ...heldItem, reasoning: 'Held unpublished at generation: the CRS summary changed after the batch was submitted' };
    expect(card(changed)).toContain('The official summary changed after this was written');
  });

  test('an answer that does not parse shows raw, in a blockquote, escaped', () => {
    expect(card({ ...heldItem, rendering: 'Half a rendering <here>.' })).toContain(
      '<blockquote>Half a rendering &#60;here&#62;.</blockquote>',
    );
  });

  test('a massive rendering shows its pieces on the card face', () => {
    const html = card(words({ ...BASE, main_pieces: ['The tax piece.', 'The Medicaid piece.'] }));
    expect(html).toContain('<li>The Medicaid piece.</li>');
    expect(html.indexOf('The tax piece.')).toBeLessThan(html.indexOf('<details'));
  });

  test('"Looks good" publishes a held or corrected item, and dismisses a flag on a live one', () => {
    expect(card(heldItem)).toContain('data-decision="approved">Looks good</button>');
    expect(card(correctionItem)).toContain('data-decision="approved">Looks good</button>');
    expect(card(correctionItem)).toContain('This is the rewrite you asked for.');
    const flag = card(flagItem);
    expect(flag).toContain('<h1>Is this OK to keep showing?</h1>');
    expect(flag).toContain('3 readers said this looks wrong.');
    expect(flag).toContain('The published words.');
    expect(flag).toContain('data-decision="rejected">Looks good</button>');
    expect(flag).not.toContain('data-decision="approved"');
  });

  test('the fix box starts closed, and only a version not yet live can be dropped', () => {
    expect(card(heldItem)).toContain('<div class="review-fix" hidden>');
    expect(card(heldItem)).toContain('data-decision="rejected">Don’t rewrite it');
    expect(card(flagItem)).not.toContain('Don’t rewrite it');
  });
});

describe('rewriteReason and queueOutcome', () => {
  test('a rewrite always carries a reason, because a bare reject retires the item', () => {
    expect(rewriteReason(heldItem, ' Too long. ')).toBe('Too long.');
    for (const item of [heldItem, flagItem, correctionItem]) expect(rewriteReason(item, '  ')).not.toBe('');
    expect(rewriteReason({ ...heldItem, reasoning: 'the CRS summary changed after the batch was submitted' }, '')).toContain(
      'current summary',
    );
  });

  test('says what each call does, matching the nightly (pipeline/explainers/queue.py)', () => {
    const called = (item: QueueItemView, decision: 'approved' | 'rejected', decision_reason = '') =>
      queueOutcome({ ...item, status: 'decided', decision, decision_reason });
    expect(called(heldItem, 'approved')).toContain('goes live');
    expect(called(correctionItem, 'approved')).toContain('goes live');
    expect(called(heldItem, 'rejected', 'Too long.')).toContain('rewritten');
    expect(called(heldItem, 'rejected')).toContain("won't be used");
    expect(called(flagItem, 'rejected')).toContain('stays as it is');
    expect(called(flagItem, 'rejected', 'Wrong.')).toContain('rewritten');
    expect(called(flagItem, 'approved')).toContain('rewritten');
  });
});

describe('groups and batch calls', () => {
  const merged = () =>
    mergeQueue(screen([letter, statement]), [], [heldItem, correctionItem, flagItem], publishedEntries);
  const byKey = (list: MergedEntry[], key: string) => list.find((entry) => entryGroup(entry).key === key) as MergedEntry;
  const many = (item: ReviewItem, count: number) =>
    Array.from({ length: count }, (_, i) => ({ ...item, item_id: `${item.item_kind}:many-${i}` }));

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
    expect(counts).toEqual([{ group: { key: 'queue:held', label: 'Stopped by a check', tier: 3 }, waiting: 0 }]);
  });

  test('answering many at once is offered only for a group big enough to need it', () => {
    expect(renderBulk(merged())).toBe('');
    const html = renderBulk(mergeQueue(screen([...many(letter, BULK_MINIMUM), statement]), [], [heldItem], null));
    expect(html).toContain('data-batch="approved" data-group="dbt:funder_letter">Yes to all</button>');
    expect(html).toContain('data-batch="rejected" data-group="dbt:funder_letter">No to all</button>');
    expect(html).not.toContain('dbt:statement');
    expect(html).not.toContain('queue:held');
  });

  test('plain-English items can never be approved in a batch', () => {
    const held = Array.from({ length: BULK_MINIMUM }, (_, i) => ({ ...heldItem, item_id: `plain_english:${i}` }));
    const html = renderBulk(mergeQueue(screen([]), [], held, null));
    expect(html).toContain('data-batch="rejected" data-group="queue:held">Use none of these</button>');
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
    const html = renderBulkConfirm(entryGroup(byKey(merged(), 'dbt:funder_letter')), 12, 'approved');
    expect(html).toContain('<h1>Yes to all?</h1>');
    expect(html).toContain('This answers 12 waiting: Funder letter.');
  });
});

describe('renderSaved, renderDecided and renderDone', () => {
  test('the saved line says what happens next and offers undo', () => {
    const html = renderSaved('It stays as it is.');
    expect(html).toContain('Saved. It stays as it is.');
    expect(html).toContain('data-undo');
  });

  test('the closing screen lists the calls the nightly has not taken, each with its undo', () => {
    const decided = { ...heldItem, status: 'decided' as const, decision: 'approved' as const };
    const list = mergeQueue(screen([]), [], [decided], null);
    expect(renderDone(list)).toContain('All caught up');
    expect(renderDone(list)).toContain(`data-queue-undo="${heldItem.item_id}"`);
    expect(renderDecided(list)).toContain('<b>H.R. 9999</b> It goes live with the next daily update.');
    expect(renderDecided(mergeQueue(screen([letter]), [], [heldItem], null))).toBe('');
  });
});
