import { expect, test } from '@playwright/test';

// A placeholder review file standing in for a published snapshot; an invented group and bill.
const review = {
  schema: 'review/1',
  filed_thru: '2026-12-02',
  items: [
    {
      item_id: 'funder_letter:placeholder-2', item_kind: 'funder_letter', source_name: 'Placeholder Trade Group',
      said_on: '2026-02-10', source_url: 'https://placeholdertrade.example/letters/hr9999',
      exact_text: 'We urge you to oppose H.R. 9999.', bill_key: '119-hr-9999', bill_title: 'Placeholder Act of 2026',
      bill_summary: 'Placeholder summary.', proposed_side: 'against', match_type: 'named_the_bill',
      reasoning: 'Names H.R. 9999 and asks for a No.', proposed_on: '2026-12-02',
    },
  ],
};

test('the review queue loads from the latest snapshot and asks for a reason before copying', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/review.json') return route.fulfill({ json: review });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/review.html');
  await expect(page.getByRole('heading', { name: 'Review queue' })).toBeVisible();
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeVisible();
  await page.getByRole('button', { name: 'Copy approve row' }).click();
  await expect(page.getByRole('button', { name: 'Write a reason first' })).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('the home page footer links the hidden review queue', async ({ page }) => {
  await page.goto('/receipt.html');
  await expect(page.getByRole('link', { name: 'Review queue', exact: true })).toHaveAttribute(
    'href',
    '/receipts/review',
  );
});
