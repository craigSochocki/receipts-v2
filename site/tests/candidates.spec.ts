import { expect, test } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const readJson = (name: string) =>
  JSON.parse(readFileSync(join(here, '..', '..', 'docs', name), 'utf-8'));

const roster = readJson('roster.json') as {
  name: string;
  state: string;
  aipac_cents: number;
  udp_for_cents: number;
  corporate_pac_cents: number;
}[];
const spotlights = readJson('spotlights.json') as {
  counts: Record<string, number>;
  [key: string]: unknown;
};

test('the candidates page renders the leaderboard and the roster', async ({ page }) => {
  await page.goto('/candidates.html');

  await page.getByText('Leaderboards').click();
  const ieFor = spotlights['ie_for'] as unknown[];
  await expect(page.locator('#leaderboard tbody tr')).toHaveCount(ieFor.length);
  await page.selectOption('#leaderboard-kind', 'aipac');
  const aipac = spotlights['aipac'] as unknown[];
  await expect(page.locator('#leaderboard tbody tr')).toHaveCount(aipac.length);
  await expect(page.locator('#leaderboard thead')).toContainText('Earmarked through AIPAC');
  await expect(page.locator('#leaderboard-scope')).toContainText(
    `of ${(spotlights.counts as Record<string, number>)['aipac'].toLocaleString('en-US')} candidates`,
  );

  await expect(page.locator('#roster-count')).toHaveText(
    `Showing ${roster.length.toLocaleString('en-US')} of ${roster.length.toLocaleString('en-US')} candidates.`,
  );
  await expect(page.locator('#roster tbody tr')).toHaveCount(100);
  await expect(page.locator('#roster tbody tr').first()).toContainText(roster[0].name);
  await expect(page.locator('#page-status')).toHaveText(
    `Page 1 of ${Math.ceil(roster.length / 100)}`,
  );

  await page.fill('#roster-search', 'Gottheimer');
  await expect(page.locator('#roster tbody tr')).toHaveCount(1);
  await expect(page.locator('#roster tbody tr').first()).toContainText('Gottheimer');
  await page.fill('#roster-search', '');

  await page.check('#roster-marked');
  const marked = roster.filter(
    (r) => r.aipac_cents > 0 || r.udp_for_cents > 0 || r.corporate_pac_cents > 0,
  ).length;
  await expect(page.locator('#roster-count')).toHaveText(
    `Showing ${marked.toLocaleString('en-US')} of ${roster.length.toLocaleString('en-US')} candidates.`,
  );
  await page.uncheck('#roster-marked');

  await page.selectOption('#roster-state', 'MI');
  const michigan = roster.filter((r) => r.state === 'MI').length;
  await expect(page.locator('#roster-count')).toHaveText(
    `Showing ${michigan.toLocaleString('en-US')} of ${roster.length.toLocaleString('en-US')} candidates.`,
  );
  await page.selectOption('#roster-state', '');

  await expect(page.locator('#roster th').nth(5)).toBeHidden();
  await page.check('#roster-detail');
  await expect(page.locator('#roster th').nth(5)).toBeVisible();
  await page.uncheck('#roster-detail');

  await page.click('#page-next');
  await expect(page.locator('#page-status')).toHaveText(
    `Page 2 of ${Math.ceil(roster.length / 100)}`,
  );
  await expect(page.locator('#roster tbody tr').first()).toContainText(roster[100].name);

  await page.click('#roster thead th:nth-child(7) button');
  const topAipac = roster.reduce((best, r) => (r.aipac_cents > best.aipac_cents ? r : best));
  await expect(page.locator('#roster tbody tr').first()).toContainText(topAipac.name);
});
