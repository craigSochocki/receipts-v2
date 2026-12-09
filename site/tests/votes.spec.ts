import { expect, test } from '@playwright/test';

// A placeholder votes file standing in for a published snapshot; not real votes.
const votes = {
  schema: 'votes/1',
  filed_thru: '2026-01-07',
  roll_calls: [
    {
      congress: 119, session: 2, chamber: 'H', roll_number: 2, vote_date: '2026-01-07', question: 'On Passage',
      result: 'Passed', legis_num: 'H R 9999', description: 'Placeholder Act', yea: 2, nay: 1, present: 0,
      not_voting: 0, by_party: [{ party: 'D', yea: 1, nay: 1, present: 0, not_voting: 0 }],
      source_url: 'https://clerk.house.gov/evs/2026/roll002.xml',
    },
  ],
};

test('the votes preview loads from the latest snapshot and links the Clerk file', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/votes.json') return route.fulfill({ json: votes });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/votes.html');
  await expect(page.getByRole('heading', { name: 'Votes: preview' })).toBeVisible();
  await expect(page.getByText('2 yea, 1 nay, 0 present, 0 not voting')).toBeVisible();
  await expect(page.getByRole('link', { name: "Clerk's vote file" })).toHaveAttribute(
    'href',
    'https://clerk.house.gov/evs/2026/roll002.xml',
  );
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('the home page footer links the hidden votes preview', async ({ page }) => {
  await page.goto('/receipt.html');
  await expect(page.getByRole('link', { name: 'Votes', exact: true })).toHaveAttribute('href', '/receipts/votes');
});
