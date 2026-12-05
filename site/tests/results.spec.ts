import { readFileSync } from 'node:fs';
import { expect, test } from '@playwright/test';
import { money, moneyShort, number } from '../src/lib/format';

function readJson(path: string) {
  return JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
}

const results = readJson('../../docs/results.json');
const table = results.table as {
  name: string;
  total_cents: number;
  benefit_cents: number;
  benefit_opponents: string[];
  benefit_only: boolean;
  won: boolean | null;
  runoff: boolean;
  inferred: boolean;
}[];

const topFiveWinners = table.slice(0, 5).filter((row) => row.won).length;
const verdict =
  topFiveWinners === 0
    ? 'Not one of the five most benefited candidates won.'
    : `Only ${topFiveWinners} of the five most benefited candidates won.`;

test('the results page ranks every benefited candidate by total benefit', async ({ page }) => {
  await page.goto('/results.html');

  await expect(page).toHaveTitle('Results · The Receipts');
  await expect(page.locator('body')).toContainText(verdict);

  const rows = page.locator('#benefit tbody tr');
  await expect(rows).toHaveCount(table.length);
  await expect(page.locator('#benefit-count')).toHaveText(
    `${table.length} of ${table.length} candidates`,
  );

  const first = table[0];
  await expect(rows.nth(0)).toContainText(first.name);
  await expect(rows.nth(0)).toContainText(money(first.total_cents));

  const benefited = table.find((row) => row.benefit_cents > 0)!;
  const benefitedRow = rows.filter({ hasText: benefited.name }).first();
  await expect(benefitedRow).toContainText(
    `incl. ${moneyShort(benefited.benefit_cents)} against ${benefited.benefit_opponents.join(', ')}`,
  );

  const benefitOnly = table.find((row) => row.benefit_only);
  if (benefitOnly) {
    const row = rows.filter({ hasText: benefitOnly.name }).first();
    await expect(row).not.toContainText('CLEAN');
  }

  const runoffCount = table.filter((row) => row.runoff).length;
  const runoffRows = page.locator('#benefit tbody tr[data-outcome="runoff"]');
  await expect(runoffRows).toHaveCount(runoffCount);
  if (runoffCount > 0) {
    await expect(runoffRows.first()).toContainText('In a runoff');
  }

  if (table.some((row) => row.inferred)) {
    await expect(page.locator('body')).toContainText(
      'Inferred outcomes clear as state primaries are loaded.',
    );
  }

  const wonCount = table.filter((row) => row.won).length;
  await page.selectOption('#benefit-outcome', 'won');
  await expect(page.locator('#benefit tbody tr:visible')).toHaveCount(wonCount);
  await expect(page.locator('#benefit-count')).toHaveText(
    `${wonCount} of ${table.length} candidates`,
  );
  await page.selectOption('#benefit-outcome', '');

  const michigan = results.primaries.find(
    (entry: { state: string }) => entry.state === 'MI',
  );
  const primaryRowCount = michigan.races.reduce(
    (sum: number, race: { results: unknown[] }) => sum + race.results.length,
    0,
  );
  await expect(page.locator('#primaries tbody tr')).toHaveCount(primaryRowCount);
  await expect(page.locator('#primary-count')).toHaveText(
    `${primaryRowCount} of ${primaryRowCount} candidates`,
  );

  await page.getByRole('heading', { name: /Every candidate/ }).click();

  const senateDem = michigan.races.find(
    (race: { race_id: string }) => race.race_id === 'SEN-MI-DEM',
  );
  await page.selectOption('#primary-race', 'SEN-MI-DEM');
  await expect(page.locator('#primaries tbody tr:visible')).toHaveCount(
    senateDem.results.length,
  );
  await expect(page.locator('#primary-count')).toHaveText(
    `${senateDem.results.length} of ${primaryRowCount} candidates`,
  );

  await page.selectOption('#primary-race', '');
  await page.selectOption('#primary-party', 'REP');
  const republicanCount = michigan.races
    .filter((race: { party: string }) => race.party === 'REP')
    .reduce((sum: number, race: { results: unknown[] }) => sum + race.results.length, 0);
  await expect(page.locator('#primaries tbody tr:visible')).toHaveCount(republicanCount);
});
