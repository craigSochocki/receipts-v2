import { expect, test, type Page } from '@playwright/test';

// A placeholder review file standing in for a published snapshot; an invented group and bills.
const item = {
  item_id: 'funder_letter:placeholder-2', item_kind: 'funder_letter', source_name: 'Placeholder Trade Group',
  said_on: '2026-02-10', source_url: 'https://placeholdertrade.example/letters/hr9999',
  exact_text: 'We urge you to oppose H.R. 9999.', bill_key: '119-hr-9999', bill_title: 'Placeholder Act of 2026',
  bill_summary: 'Placeholder summary.', proposed_side: 'against', match_type: 'named_the_bill',
  reasoning: 'Names H.R. 9999 and asks for a No.', proposed_on: '2026-12-02',
};
const second = { ...item, item_id: 'funder_letter:placeholder-3', exact_text: 'We back H.R. 9998.', bill_key: '119-hr-9998' };
const review = { schema: 'review/1', filed_thru: '2026-12-02', items: [item, second] };

// Stands in for Cloudflare Access and D1: records what the page saves and undoes.
async function fakeServer(page: Page) {
  const sent: { method: string; body: unknown; url: string }[] = [];
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/review.json') return route.fulfill({ json: review });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.route('**/api/review/calls**', (route) => {
    const request = route.request();
    sent.push({ method: request.method(), body: request.postDataJSON(), url: request.url() });
    if (request.method() === 'GET') return route.fulfill({ json: { calls: [] } });
    if (request.method() === 'POST') return route.fulfill({ json: { saved: { id: 7 } } });
    return route.fulfill({ json: { undone: true } });
  });
  return sent;
}

test('the review queue shows one item, saves a call with SAVED, and undoes it', async ({ page }) => {
  const sent = await fakeServer(page);
  await page.goto('/receipts/review.html');
  await expect(page.getByText('2 waiting')).toBeVisible();
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeHidden();
  await page.getByText('Details', { exact: true }).click();
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeVisible();
  await expect(page.getByText('We back H.R. 9998.')).toHaveCount(0);

  await page.getByLabel('Your reason (optional)').fill('Names the bill.');
  await page.getByRole('button', { name: 'Approve', exact: true }).click();
  await expect(page.getByText('Saved', { exact: true })).toBeVisible();
  const post = sent.find((call) => call.method === 'POST');
  expect(post?.body).toMatchObject({ decision: 'approved', reason: 'Names the bill.', item: { item_id: item.item_id } });

  await page.getByRole('button', { name: /^Undo/ }).click();
  await expect(page.getByText('Undone. The item is waiting again.')).toBeVisible();
  expect(sent.some((call) => call.method === 'DELETE' && call.url.endsWith('?id=7'))).toBe(true);
  await page.getByText('Details', { exact: true }).click();
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('Next moves on to the following item after a save', async ({ page }) => {
  await fakeServer(page);
  await page.goto('/receipts/review.html');
  await page.getByRole('button', { name: 'Reject', exact: true }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByText('Details', { exact: true }).click();
  await expect(page.getByText('We back H.R. 9998.')).toBeVisible();
  await expect(page.getByText('1 waiting')).toBeVisible();
});

test('the home page footer links the hidden review queue', async ({ page }) => {
  await page.goto('/receipt.html');
  await expect(page.getByRole('link', { name: 'Review queue', exact: true })).toHaveAttribute(
    'href',
    '/receipts/review',
  );
});
