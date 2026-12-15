import { expect, test } from '@playwright/test';

test('holding the wordmark opens the dev index; a tap still goes home', async ({ page }) => {
  await page.route('**/data/**', (route) => route.abort());
  await page.goto('/receipts/app/method');
  const wordmark = page.locator('.wm');

  await wordmark.click();
  await expect(page).toHaveURL(/\/$/);

  const box = (await wordmark.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.waitForTimeout(2200);
  await page.mouse.up();
  await expect(page).toHaveURL(/\/dev$/);
});

test('the dev index lists the marked pages and the Learn toys, and stays out of search', async ({ page }) => {
  await page.goto('/dev');
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex');
  await expect(page.getByRole('link', { name: 'Review queue' })).toHaveAttribute('href', '/receipts/review');
  await expect(page.getByRole('link', { name: 'Follow a dollar' })).toHaveAttribute('href', '/learn#step-23');
});
