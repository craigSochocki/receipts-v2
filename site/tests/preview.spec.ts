import { expect, test } from '@playwright/test';

// A placeholder preview file standing in for a published snapshot; not real results or filings.
const preview = {
  schema: 'preview/1',
  filed_thru: '2026-03-21',
  race_counts: [{ chamber: 'S', races: 1, decided: 1, still_open: 0 }],
  races: [
    { race_id: 'SEN-XX', chamber: 'S', title: 'Placeholder Senate', status: 'final', reason: null, winner: 'Drew Placeholder', party: 'R' },
  ],
  roster: [{ chamber: 'S', party: 'Republican', members: 1 }],
  roster_as_of: '2026-12-07',
  senators: [
    { candidate_id: 'S6XX00001', display_name: 'Drew Placeholder', state: 'XX', party: 'Republican', raised_cents: 120000, pac_cents: 50000, corporate_pac_cents: 30000 },
  ],
};

test('the preview loads from the latest snapshot and links senators to their member pages', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/preview.json') return route.fulfill({ json: preview });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/preview.html');
  await expect(page.getByRole('heading', { name: 'Incoming Congress: preview' })).toBeVisible();
  await expect(page.getByText('Senate: 1 of 1 races called, 0 still open')).toBeVisible();
  await expect(page.getByRole('link', { name: 'Drew Placeholder' })).toHaveAttribute('href', '/receipts/member?id=S6XX00001');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('the home page footer links the hidden preview', async ({ page }) => {
  await page.goto('/receipt.html');
  await expect(page.getByRole('link', { name: 'Incoming Congress' })).toHaveAttribute('href', '/receipts/preview');
});
