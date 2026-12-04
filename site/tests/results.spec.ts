import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { money, number } from '../src/lib/format';

function readJson(path: string) {
  return JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
}

const results = readJson('../../docs/results.json');

const wonCount = results.paid.filter(
  (item: { won: boolean | null }) => item.won,
).length;
const noted = results.paid.find(
  (item: { primary: { note: string | null } | null }) => item.primary?.note,
);

test('the results page renders the graded receipt and the counts', async ({ page }) => {
  await page.goto('/results.html');

  await expect(page).toHaveTitle('Results · The Receipts');
  await expect(page.locator('body')).toContainText(
    `Only ${wonCount} of the five most paid off candidates won.`,
  );

  const paidRows = page.locator('#paid tbody tr');
  await expect(paidRows).toHaveCount(results.paid.length);
  for (const [index, item] of results.paid.entries()) {
    await expect(paidRows.nth(index)).toContainText(item.name);
    await expect(paidRows.nth(index)).toContainText(money(item.paid_cents));
  }
  if (noted) {
    await expect(page.locator('body')).toContainText(noted.primary.note);
  }

  await expect(page.locator('body')).toContainText(
    `Of the ${number(results.marked.count)} candidates who took tracked money, ` +
    `${number(results.marked.on_ballot)} reached the general election ballot and ` +
    `${number(results.marked.won)} won.`,
  );
  await expect(page.locator('body')).toContainText(
    `The join is being built: ${number(results.join.matched)} of ` +
    `${number(results.join.ballot_rows)} ballot rows are matched to the roster.`,
  );
  await expect(page.locator('body')).toContainText(
    `Races with no winner yet: ${results.races.open.join(', ')}.`,
  );

  await expect(page.locator('#senate tbody tr')).toHaveCount(
    results.senate_winners.length,
  );
  await expect(page.locator('#preview tbody tr')).toHaveCount(
    results.preview.length,
  );

  const scriptCount = await page.evaluate(
    () => document.querySelectorAll('script').length,
  );
  expect(scriptCount).toBe(0);
});
