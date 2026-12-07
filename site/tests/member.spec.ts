import { expect, test, type Page } from '@playwright/test';

// Placeholder screen files standing in for a published snapshot; not real filings.
const LEDGER_PATH = 'ledger/H6XX01001/C90000001-1000001-1.json';

const member = (individual: number) => ({
  schema: 'member/1',
  candidate_id: 'H6XX01001',
  display_name: 'Alex Placeholder',
  party: 'DEM',
  state: 'XX',
  district: '01',
  is_incumbent: true,
  filed_thru: '2026-03-21',
  summary_as_of: '2026-03-31',
  summary_status: 'behind',
  figures: [
    { key: 'individual_itemized_cents', label: 'Individual gifts', value: individual },
    { key: 'committee_contributions_cents', label: 'Committee gifts', value: 600000 },
  ],
  blocs: [],
  ledger_pages: [{ path: LEDGER_PATH, committee_id: 'C90000001', file_number: '1000001', page: 1, rows: 1 }],
});

const ledger = {
  schema: 'ledger/1',
  candidate_id: 'H6XX01001',
  committee_id: 'C90000001',
  file_number: '1000001',
  page: 1,
  filed_thru: '2026-03-21',
  rows: [
    {
      source_id: '4032620261234567890',
      source_file: 'indiv',
      image_number: '202603219000000001',
      file_number: '1000001',
      contributor_name: 'PLACEHOLDER, JAMIE',
      city: 'DETROIT',
      employer: 'SELF',
      contribution_date: '2026-03-21',
      amount_cents: 280050,
      is_memo: false,
      donor_committee_id: null,
      blocs: [],
    },
  ],
};

const served: Record<string, unknown> = {
  '/data/latest': { snapshot: '2026-12-08' },
  '/data/2026-12-08/members/H6XX01001.json': member(280050),
  '/data/2026-12-07/members/H6XX01001.json': member(270050),
  [`/data/2026-12-08/${LEDGER_PATH}`]: ledger,
};

async function serveSnapshot(page: Page): Promise<void> {
  await page.route('**/data/**', (route) => {
    const body = served[new URL(route.request().url()).pathname];
    return body === undefined ? route.fulfill({ status: 404, body: '' }) : route.fulfill({ json: body });
  });
}

test('the member receipt loads from the latest snapshot and opens its ledger', async ({ page }) => {
  const pageErrors: string[] = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await serveSnapshot(page);

  await page.goto('/receipts/member.html?id=H6XX01001');

  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex');
  await expect(page.locator('.receipt-name')).toHaveText('Alex Placeholder');
  await expect(page.locator('.receipt')).toContainText('$2,800.50');
  await expect(page.locator('.receipt')).toContainText("Behind FEC's summary");
  await expect(page.locator('.receipt')).toContainText('Filed thru03/21/2026');
  await expect(page.locator('.receipt')).not.toContainText('changed since');

  await page.getByRole('button', { name: /C90000001 filing 1000001/ }).click();
  await expect(page.locator('table.ledger')).toContainText('PLACEHOLDER, JAMIE');
  await expect(page.locator('table.ledger a')).toHaveCount(0);
  expect(pageErrors).toEqual([]);
});

test('an older pinned snapshot names the figure that moved', async ({ page }) => {
  await serveSnapshot(page);
  await page.goto('/receipts/member.html?id=H6XX01001&snapshot=2026-12-07');
  await expect(page.locator('.receipt-changes')).toContainText('Figures changed since 2026-12-07');
  await expect(page.locator('.receipt-changes')).toContainText('Individual gifts');
  await expect(page.locator('.receipt-changes')).not.toContainText('Committee gifts');
});

test('a link without a House or Senate candidate ID says so', async ({ page }) => {
  await serveSnapshot(page);
  await page.goto('/receipts/member.html');
  await expect(page.locator('.receipt')).toContainText('No House or Senate candidate ID');
});
