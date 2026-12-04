import { expect, test } from '@playwright/test';

test('the methodology page renders its sections and marks', async ({ page }) => {
  await page.goto('/methodology.html');

  await expect(page).toHaveTitle('Methodology · The Receipts');
  for (const heading of [
    'The money',
    'AIPAC',
    'United Democracy Project',
    'Corporate PAC money',
    'The marks',
    'Reading the table',
  ]) {
    await expect(
      page.getByRole('heading', { name: heading, exact: true }),
    ).toBeVisible();
  }

  await expect(page.locator('.pill-aipac')).toHaveText('AIPAC');
  await expect(page.locator('.pill-target')).toHaveText('UDP TARGET');
  await expect(page.locator('.pill-corp')).toHaveText('$$$');
  await expect(page.locator('.pill-clean')).toHaveText('CLEAN');

  const scriptCount = await page.evaluate(
    () => document.querySelectorAll('script').length,
  );
  expect(scriptCount).toBe(0);
});
