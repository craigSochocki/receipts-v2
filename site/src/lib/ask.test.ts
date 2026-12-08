import { describe, expect, test } from 'vitest';
import {
  cellText, columnLabel, countWords, litCandidates, renderBusy, renderForm, renderRecords, renderReopened, renderSamples,
  renderUnanswerable, ROW_PAGE, snapshotDate, type Records, type Reopened,
} from './ask';
import type { AskSample } from './screens.generated';

// Placeholder records, not real filings.
const records: Records = {
  question: 'Who kept the most placeholder money?',
  query: 'select candidate_id, display_name, amount_cents from ask_candidate_bloc_money limit 3',
  snapshot_id: '2026-12-07.5',
  columns: ['candidate_id', 'display_name', 'amount_cents'],
  rows: [
    { candidate_id: 'H0PLACE01', display_name: 'Placeholder One', amount_cents: 123456 },
    { candidate_id: 'H0PLACE02', display_name: 'Placeholder <Two>', amount_cents: null },
    { candidate_id: 'H0PLACE01', display_name: 'Placeholder One', amount_cents: 5 },
  ],
  truncated: false,
};
const sample: AskSample = { question: 'A placeholder sample?', query: 'select 1', columns: ['n'], rows: [{ n: 1 }] };

describe('cells and labels', () => {
  test('cents columns read as dollars and drop the suffix', () => {
    expect(columnLabel('individual_itemized_cents')).toBe('Individual itemized');
    expect(columnLabel('party')).toBe('Party');
    expect(cellText('amount_cents', 123456)).toBe('$1,234.56');
    expect(cellText('contribution_count', 1234)).toBe('1,234');
  });

  test('blanks are dashes, text is escaped, candidate IDs link to the member page', () => {
    expect(cellText('party', null)).toBe('—');
    expect(cellText('party', '')).toBe('—');
    expect(cellText('display_name', '<b>')).toBe('&#60;b&#62;');
    expect(cellText('candidate_id', 'H0PLACE01')).toBe('<a href="/receipts/app/member?id=H0PLACE01">H0PLACE01</a>');
  });

  test('snapshot dates read as calendar dates', () => {
    expect(snapshotDate('2026-12-07.5')).toBe('December 7, 2026');
    expect(snapshotDate('2026-12-08T15:00:00.000Z')).toBe('December 8, 2026');
    expect(snapshotDate('odd')).toBe('odd');
  });
});

describe('lighting seats', () => {
  test('the candidate IDs in the rows, once each', () => {
    expect([...litCandidates(records.columns, records.rows)]).toEqual(['H0PLACE01', 'H0PLACE02']);
  });

  test('no candidate_id column lights nothing', () => {
    expect(litCandidates(['party'], [{ party: 'Democrat' }]).size).toBe(0);
  });
});

describe('an answer', () => {
  test('counts records and lit seats', () => {
    expect(countWords(3, false, 2)).toBe('3 records. 2 seats are lit in the chamber.');
    expect(countWords(1, false, 0)).toBe('1 record.');
    expect(countWords(500, true, 1)).toBe('The first 500 records. 1 seat is lit in the chamber.');
  });

  test('shows the records, the query that found them, and a share button', () => {
    const html = renderRecords(records, ROW_PAGE, 2);
    expect(html).toContain('<th scope="col">Amount</th>');
    expect(html).toContain('$1,234.56');
    expect(html).toContain('Placeholder &#60;Two&#62;');
    expect(html).toContain('How this was found');
    expect(html).toContain('select candidate_id, display_name, amount_cents');
    expect(html).toContain('records of December 7, 2026');
    expect(html).toContain('id="ask-share"');
    expect(html).not.toContain('id="ask-more"');
  });

  test('pages long answers', () => {
    const html = renderRecords(records, 2, 2);
    expect(html.match(/<tr>/g)?.length).toBe(3); // the header and 2 rows
    expect(html).toContain('Show 1 more');
  });

  test('no rows says so and still shows the query', () => {
    const html = renderRecords({ ...records, rows: [] }, ROW_PAGE, 0);
    expect(html).toContain('No records match that.');
    expect(html).toContain('How this was found');
    expect(html).not.toContain('ask-share');
  });

  test('unanswerable and busy offer the ready samples', () => {
    expect(renderUnanswerable('Votes <aren\'t> loaded.', [sample])).toContain('Votes &#60;aren&#39;t&#62; loaded.');
    expect(renderUnanswerable('x', [sample])).toContain('data-sample="0"');
    expect(renderBusy([sample])).toContain('A placeholder sample?');
    expect(renderSamples([], 'lead')).toBe('');
  });

  test('the form caps questions at the API limit', () => {
    expect(renderForm()).toContain('maxlength="300"');
    expect(renderForm()).toContain('kept for 30 days, with no IP address');
  });
});

describe('a shared answer', () => {
  const shared = { ...records, shared_at: '2026-12-07T20:00:00.000Z' };

  test('on the same snapshot it is still today\'s', () => {
    const html = renderReopened({ shared, recheck: 'same snapshot' }, ROW_PAGE, 2);
    expect(html).toContain('Shared December 7, 2026');
    expect(html).toContain("These are still today's records.");
    expect(html).not.toContain('ask-share');
  });

  test('a rerun names what moved', () => {
    const reopened: Reopened = {
      shared,
      recheck: 'rerun',
      today: { snapshot_id: '2026-12-08', rows: [] },
      changes: {
        changed: [{ row: { candidate_id: 'H0PLACE01', display_name: 'Placeholder One' }, column: 'amount_cents', was: 100, now: 150 }],
        added: 1,
        removed: 0,
      },
    };
    const html = renderReopened(reopened, ROW_PAGE, 2);
    expect(html).toContain('Changed since it was shared');
    expect(html).toContain('records of December 8, 2026');
    expect(html).toContain('H0PLACE01, Placeholder One: Amount was $1, now $1.50');
    expect(html).toContain('1 new record.');
  });

  test('a rerun with no change says nothing changed, and a failed recheck says why', () => {
    const none: Reopened = {
      shared, recheck: 'rerun', today: { snapshot_id: '2026-12-08', rows: [] }, changes: { changed: [], added: 0, removed: 0 },
    };
    expect(renderReopened(none, ROW_PAGE, 0)).toContain('nothing changed');
    expect(renderReopened({ shared, recheck: 'cannot', reason: 'Not loaded.' }, ROW_PAGE, 0))
      .toContain("Can't recheck this against today's records: Not loaded.");
  });
});
