import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { money, number } from '../src/lib/format';

function readJson(path: string) {
  return JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
}

const spotlights = readJson('../../docs/spotlights.json');
const candidates = readJson('../../docs/candidates.json');
const moneyData = readJson('../../docs/money.json');

const [year, month, day] = moneyData.through.split('-');
const filedThrough = `${month}/${day}/${year}`;
const candidateTotal = candidates.reduce(
  (sum: number, row: { running_2026: number }) => sum + row.running_2026,
  0,
);

test('the receipt renders from the exported data', async ({ page }) => {
  const pageErrors: string[] = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));

  await page.goto('/receipt.html');

  await expect(page).toHaveTitle('The Receipts');
  await expect(page.locator('.receipt')).toBeVisible();
  await expect(page.locator('.receipt-name')).toHaveText('The Receipts');
  await expect(page.locator('.receipt')).toContainText(
    `Filed thru: ${filedThrough}`,
  );

  const items = page.locator('.paid-item');
  await expect(items).toHaveCount(spotlights.paid.length);
  for (const [index, item] of spotlights.paid.entries()) {
    await expect(items.nth(index)).toContainText(item.name);
    await expect(items.nth(index)).toContainText(money(item.paid_cents));
  }
  await expect(page.locator('.receipt')).toContainText(
    money(spotlights.paid_total_cents),
  );

  await expect(page.locator('.barcode')).toBeVisible();
  await expect(page.locator('.receipt-count')).toHaveText(
    `${number(candidateTotal)} candidates`,
  );

  const scriptCount = await page.evaluate(
    () => document.querySelectorAll('script').length,
  );
  expect(scriptCount).toBe(0);
  expect(pageErrors).toEqual([]);
});

test('the receipt fits a phone viewport', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/receipt.html');

  await expect(page.locator('.receipt')).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
});
