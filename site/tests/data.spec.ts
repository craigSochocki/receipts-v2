import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { longDate } from '../src/lib/format';

function readJson(path: string) {
  return JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
}

const sources = readJson('../../docs/sources.json');
const candidates = readJson('../../docs/candidates.json');
const moneyData = readJson('../../docs/money.json');
const committeeTypes = readJson('../../docs/committee_types.json');
const linkages = readJson('../../docs/linkages.json');

const updatedDates = sources.map((source: { updated: string }) =>
  source.updated,
).sort();
const latest = updatedDates[updatedDates.length - 1];

test('the data page renders every table from the exported data', async ({ page }) => {
  await page.goto('/data.html');

  await expect(page).toHaveTitle('Data sources · The Receipts');

  const sourceRows = page.locator('#sources tbody tr');
  await expect(sourceRows).toHaveCount(sources.length);
  await expect(sourceRows.first().locator('a')).toHaveAttribute(
    'href',
    sources[0].url,
  );
  await expect(sourceRows.first()).toContainText(sources[0].source);

  await expect(page.locator('#candidates tbody tr')).toHaveCount(candidates.length);
  await expect(page.locator('#money tbody tr')).toHaveCount(moneyData.kinds.length);
  await expect(page.locator('#committee-types tbody tr')).toHaveCount(committeeTypes.length);
  await expect(page.locator('#linkages tbody tr')).toHaveCount(linkages.length);

  await expect(page.locator('footer')).toHaveText(`Last updated ${longDate(latest)}`);

  const scriptCount = await page.evaluate(
    () => document.querySelectorAll('script').length,
  );
  expect(scriptCount).toBe(0);
});

test('the data page keeps its dark-mode colours', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('/data.html');
  const body = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(body).toBe('rgb(18, 18, 18)');
  const evenRow = await page.evaluate(
    () => getComputedStyle(document.querySelector('#sources tbody tr:nth-child(even)')!).backgroundColor,
  );
  expect(evenRow).toBe('rgb(30, 30, 30)');
});
