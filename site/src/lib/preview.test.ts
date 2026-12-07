import { describe, expect, test } from 'vitest';
import { pacShare, renderPreview } from './preview';
import type { PreviewScreen } from './screens.generated';

// Placeholder people and figures, not real filings.
const screen: PreviewScreen = {
  schema: 'preview/1',
  filed_thru: '2026-03-21',
  race_counts: [
    { chamber: 'H', races: 2, decided: 1, still_open: 1 },
    { chamber: 'S', races: 1, decided: 1, still_open: 0 },
  ],
  races: [
    { race_id: 'SEN-XX', chamber: 'S', title: 'Placeholder Senate', status: 'final', reason: null, winner: 'Drew Placeholder', party: 'R' },
    { race_id: 'XX-01', chamber: 'H', title: 'Placeholder 1st District', status: 'final', reason: null, winner: 'Alex Placeholder', party: 'D' },
    { race_id: 'XX-02', chamber: 'H', title: 'Placeholder 2nd District', status: 'counting', reason: 'recount', winner: null, party: null },
  ],
  roster: [
    { chamber: 'H', party: 'Democrat', members: 1 },
    { chamber: 'S', party: 'Republican', members: 2 },
  ],
  roster_as_of: '2026-12-07',
  senators: [
    { candidate_id: 'S6XX00001', display_name: 'Drew <Placeholder>', state: 'XX', party: 'Republican', raised_cents: 120000, pac_cents: 50000, corporate_pac_cents: 30000 },
    { candidate_id: 'S6XX00002', display_name: null, state: 'XX', party: null, raised_cents: null, pac_cents: 0, corporate_pac_cents: 0 },
  ],
};

describe('renderPreview', () => {
  const html = renderPreview(screen);

  test('counts calls and lists open races with why', () => {
    expect(html).toContain('House: 1 of 2 races called, 1 still open');
    expect(html).toContain('Placeholder 2nd District: counting, recount');
    expect(html).toContain('Placeholder Senate: Drew Placeholder (R)');
  });

  test('shows PAC share beside the dollars and links each senator to the member page', () => {
    expect(html).toContain('<a href="/receipts/member?id=S6XX00001">Drew &#60;Placeholder&#62;</a>');
    expect(html).toContain('<b>41.7%</b> from PACs ($500 of $1,200; corporate PACs $300)');
    expect(html).toContain('not the Clean mark');
    expect(html).toContain('FILED THRU 03/21/2026');
  });

  test('a senator with nothing filed shows dashes, not zero percent', () => {
    expect(html).toContain('S6XX00002</a>, XX: <b>—</b> from PACs ($0 of —;');
  });

  test('the roster is labeled as the Congress serving now', () => {
    expect(html).toContain('<li>Senate: Republican 2</li>');
    expect(html).toContain('The 119th Congress on 12/07/2026.');
  });
});

describe('pacShare', () => {
  test('rounds to one decimal place', () => {
    expect(pacShare({ ...screen.senators[0], pac_cents: 1, raised_cents: 3 })).toBe('33.3%');
  });
});
