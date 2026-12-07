import { expect, test } from '@playwright/test';

// A placeholder story file standing in for a published snapshot; not real filings.
const story = {
  schema: 'story/2', filed_thru: '2026-11-30', summary_as_of: null, results_as_of: null,
  figures: [], parties: [], individual_cents: null, committee_cents: null, blocs: [], congresses: [], credits: [],
};

test.use({ viewport: { width: 390, height: 844 } });

test('the new app opens on two doors, hidden from search, with the filing date', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: story });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/app.html');
  await expect(page.getByText('Who funds Congress?')).toBeVisible();
  await expect(page.getByText('Does my politician deserve another term?')).toBeVisible();
  await expect(page.locator('#filed-thru')).toHaveText('Filed thru 11/30/2026');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});
