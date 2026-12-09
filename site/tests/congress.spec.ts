import { expect, test } from '@playwright/test';

// A placeholder story file standing in for a published snapshot; not real results or filings.
function seat(name: string, party: string, mark: string) {
  return {
    seat: `XX-0${name.length}`, party, caucus: null, name, candidate_id: `H6XX0000${name.length}`, basis: 'sworn',
    money_matched: true, current_mark: mark, current_years: '2025-2026', career_mark: 'not_clean',
  };
}

const story = {
  schema: 'story/2', filed_thru: '2026-11-30', summary_as_of: null, results_as_of: '2026-11-20T17:16:06Z',
  figures: [], parties: [], individual_cents: null, committee_cents: null, blocs: [],
  congresses: [
    { congress: 119, chamber: 'H', seats: [seat('Old Placeholder', 'Republican', 'clean')], figures: [] },
    { congress: 120, chamber: 'H', seats: [seat('Alex Placeholder', 'Democrat', 'not_clean')], figures: [] },
  ],
  credits: [{ text: 'Election results: Call the Map, CC BY 4.0', url: 'https://www.callthemap.com/results' }],
};

test('the congress page draws both Congresses and switches between them', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: story });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/congress.html');
  await expect(page.getByRole('heading', { name: '120th Congress' })).toBeVisible();
  await expect(page.getByRole('heading', { name: '119th Congress' })).toBeHidden();
  await page.getByRole('button', { name: '119th, serving now' }).click();
  await expect(page.getByRole('heading', { name: '119th Congress' })).toBeVisible();
  await page.getByRole('button', { name: 'Career Clean' }).click();
  await expect(page.locator('.congress[data-congress="119"] .chamber-view[data-view="career"]')).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});

test('the footer links every hidden preview without inviting search engines', async ({ page }) => {
  await page.goto('/receipt.html');
  for (const [name, href] of [
    ['New app', '/receipts/app'],
    ['Incoming Congress', '/receipts/preview'],
    ['Congress, seat by seat', '/receipts/congress'],
    ["One member's receipt", '/receipts/member?id=H4MO01134'],
  ]) {
    const link = page.getByRole('link', { name });
    await expect(link).toHaveAttribute('href', href);
    await expect(link).toHaveAttribute('rel', 'nofollow');
  }
  await page.goto('/receipts/member.html?id=H4MO01134');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
});
