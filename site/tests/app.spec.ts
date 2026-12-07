import { expect, test } from '@playwright/test';

// A placeholder story file standing in for a published snapshot; not real filings.
function seat(i: number, party: string | null) {
  return {
    seat: `XX-${i}`, party, caucus: null, name: party ? `Placeholder ${i}` : null, candidate_id: null, basis: 'sworn',
    money_matched: false, current_mark: null, current_years: null, career_mark: null,
  };
}

const story = {
  schema: 'story/2', filed_thru: '2026-11-30', summary_as_of: null, results_as_of: null,
  figures: [], parties: [], individual_cents: null, committee_cents: null, blocs: [], credits: [],
  congresses: [
    { congress: 120, chamber: 'H', seats: [seat(1, 'Democrat'), seat(2, 'Republican'), seat(3, null)], figures: [] },
    { congress: 120, chamber: 'S', seats: [seat(4, 'Independent')], figures: [] },
  ],
};

async function serveStory(page: import('@playwright/test').Page) {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: story });
    return route.fulfill({ status: 404, body: '' });
  });
}

test.use({ viewport: { width: 390, height: 844 } });

test('the new app opens on two doors, hidden from search, with the filing date', async ({ page }) => {
  await serveStory(page);
  await page.goto('/receipts/app.html');
  await expect(page.getByText('Who funds Congress?')).toBeVisible();
  await expect(page.getByText('Does my politician deserve another term?')).toBeVisible();
  await expect(page.locator('#filed-thru')).toHaveText('Filed thru 11/30/2026');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', /noindex/);
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the funding story draws one dot per seat and shades them by party at step 3', async ({ page }) => {
  await serveStory(page);
  await page.goto('/receipts/app/story.html');
  const dots = page.locator('#story-picture circle');
  await expect(dots).toHaveCount(4);
  await expect(dots.first()).toHaveClass('seat-plain');
  await page.locator('.step[data-step="2"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 3 of 11');
  await expect(dots.nth(0)).toHaveClass('seat-dem');
  await expect(dots.nth(1)).toHaveClass('seat-rep');
  await expect(dots.nth(2)).toHaveClass('seat-empty');
  await expect(dots.nth(3)).toHaveClass('seat-other');
  await expect(page.getByText('House: 1 Democratic, 1 Republican, 1 not decided yet.', { exact: false })).toBeVisible();
});
