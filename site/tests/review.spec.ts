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

test('the review queue asks about one item, moves on after an answer, and undoes it', async ({ page }) => {
  const sent = await fakeServer(page);
  await page.goto('/receipts/review.html');
  await expect(page.getByText('2 left')).toBeVisible();
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeVisible();
  await expect(page.getByText('We back H.R. 9998.')).toHaveCount(0);

  await page.getByText('More about this').click();
  await page.getByLabel('Add a note (optional)').fill('Names the bill.');
  await page.getByRole('button', { name: 'Yes', exact: true }).click();
  await expect(page.getByText('We back H.R. 9998.')).toBeVisible();
  await expect(page.getByText('1 left')).toBeVisible();
  const post = sent.find((call) => call.method === 'POST');
  expect(post?.body).toMatchObject({ decision: 'approved', reason: 'Names the bill.', item: { item_id: item.item_id } });

  await page.getByRole('button', { name: 'Undo' }).click();
  await expect(page.getByText('Undone.')).toBeVisible();
  expect(sent.some((call) => call.method === 'DELETE' && call.url.endsWith('?id=7'))).toBe(true);
  await expect(page.getByText('We urge you to oppose H.R. 9999.')).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('a plain-English item is published, or sent back with a reason even when none is typed', async ({ page }) => {
  await fakeServer(page);
  const posts: Record<string, unknown>[] = [];
  const held = (n: number) => ({
    item_id: `plain_english:119-hr-${n}:aaaaaaaa`, kind: 'held', bill_key: `119-hr-${n}`, source_hash: 'a'.repeat(64),
    bill_title: `Placeholder Act ${n}`, bill_summary: 'Placeholder summary.', reasoning: 'Held.', flag_count: 0, attempt: 0,
    rendering: JSON.stringify({ plain_english: `Words ${n}.`, if_it_passes: 'If it passes: things.', short_line: 'Short.' }),
    status: 'waiting', decision: null, decision_reason: null, first_filed_at: `2026-12-0${n - 9990}T07:00:00Z`,
    decided_at: null, absorbed_night: null,
  });
  await page.route('**/data/2026-12-07/review.json', (route) => route.fulfill({ json: { ...review, items: [] } }));
  await page.route('**/api/review/queue**', (route) => {
    const request = route.request();
    if (request.method() === 'GET') return route.fulfill({ json: { items: [held(9991), held(9992)] } });
    if (request.method() === 'POST') posts.push(request.postDataJSON());
    return route.fulfill({ json: {} });
  });
  await page.goto('/receipts/review.html');
  await expect(page.getByText('Words 9991.')).toBeVisible();
  await page.getByRole('button', { name: 'Fix it' }).click();
  await expect(page.getByRole('button', { name: 'Looks good' })).toBeHidden();
  await page.getByRole('button', { name: 'Rewrite it', exact: true }).click();
  await expect(page.getByText('Words 9992.')).toBeVisible();
  await page.getByRole('button', { name: 'Looks good' }).click();
  await expect(page.getByText('All caught up')).toBeVisible();
  expect(posts[0]).toMatchObject({ decision: 'rejected', reason: expect.stringMatching(/\S/) });
  expect(posts[1]).toMatchObject({ decision: 'approved', reason: '' });
  await page.getByRole('button', { name: 'Undo' }).first().click();
  await expect(page.getByText('Words 9991.')).toBeVisible();
});

test('the home page footer links the hidden review queue', async ({ page }) => {
  await page.goto('/receipt.html');
  await expect(page.getByRole('link', { name: 'Review queue', exact: true })).toHaveAttribute(
    'href',
    '/receipts/review',
  );
});
