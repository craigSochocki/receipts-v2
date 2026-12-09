import { expect, test } from '@playwright/test';

// A placeholder member and filing standing in for a published snapshot; not real filings.
const member = {
  schema: 'member/1', candidate_id: 'H6XX01001', display_name: 'Alex Placeholder', party: 'DEM', state: 'XX',
  district: '01', is_incumbent: false, filed_thru: '2026-11-30', summary_as_of: '2026-09-30', summary_status: 'matches',
  figures: [
    { key: 'individual_itemized_cents', label: 'Individual gifts', value: 2500_00 },
    { key: 'committee_contributions_cents', label: 'Committee gifts', value: null },
  ],
  blocs: [],
  top_donors: [{ name: 'PLACEHOLDER TRACKED PAC', kind: 'committee', committee_id: 'C90000002', city: null, amount_cents: 500_000, gift_count: 1, blocs: ['aipac'] }],
  ledger_pages: [{ path: 'ledger/H6XX01001/C90000001-1000001-1.json', committee_id: 'C90000001', file_number: '1000001', page: 1, rows: 1 }],
};

const ledger = {
  schema: 'ledger/1', candidate_id: 'H6XX01001', committee_id: 'C90000001', file_number: '1000001', page: 1,
  filed_thru: '2026-11-30',
  rows: [{
    source_id: '4032620261234567890', source_file: 'indiv', image_number: '202611309000000001', file_number: '1000001',
    contributor_name: 'PLACEHOLDER, JAMIE', city: 'DETROIT', employer: 'SELF', contribution_date: '2026-11-30',
    amount_cents: 2500_00, is_memo: false, donor_committee_id: null, blocs: [],
  }],
};

test.use({ viewport: { width: 390, height: 844 } });

test('a member page shows the money and loads every gift by giver', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/members/H6XX01001.json') return route.fulfill({ json: member });
    if (path === '/data/2026-12-07/ledger/H6XX01001/C90000001-1000001-1.json') return route.fulfill({ json: ledger });
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/app/member.html?id=H6XX01001');
  await expect(page.getByRole('heading', { name: 'Alex Placeholder' })).toBeVisible();
  await expect(page.getByText('Democrat · XX district 1')).toBeVisible();
  await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
  await expect(page.getByText('Who gave the most')).toBeVisible();
  await expect(page.locator('#member-money')).toContainText('PLACEHOLDER TRACKED PAC');
  await page.getByRole('button', { name: 'Load every gift' }).click();
  const giver = page.locator('details.giver', { hasText: 'PLACEHOLDER, JAMIE' });
  await expect(giver).toBeVisible();
  await expect(giver.getByText('FEC row 4032620261234567890 · image 202611309000000001')).toBeHidden();
  await giver.locator('summary').click();
  await expect(giver.getByText('FEC row 4032620261234567890 · image 202611309000000001')).toBeVisible();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('a link with no candidate ID says so', async ({ page }) => {
  await page.goto('/receipts/app/member.html');
  await expect(page.getByText('No House or Senate candidate ID in the link.')).toBeVisible();
});
