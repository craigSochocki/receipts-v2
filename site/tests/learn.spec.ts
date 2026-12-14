import { expect, test } from '@playwright/test';

test('learn renders the course with its pinned picture', async ({ page }) => {
  await page.goto('/learn');
  await expect(page.getByRole('heading', { name: 'The federal government' })).toBeVisible();
  await expect(page.locator('#pic')).toBeVisible();
  await expect(page.locator('.cap')).toHaveText('One government for the whole country');
  await expect(page.getByText('PLACEHOLDER').first()).toBeVisible();
});

test('a jump link brings the reader to Read the floor', async ({ page }) => {
  await page.goto('/learn');
  await page.getByRole('link', { name: 'Read the floor' }).click();
  await expect(page.getByRole('heading', { name: 'The House floor' })).toBeInViewport();
  await expect(page.locator('.cap')).toHaveText('The floor, from above');
});

test('the words read without JavaScript', async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto('/learn');
  // Playwright's text search skips <noscript>, so find the note by its tag.
  await expect(page.locator('noscript p')).toContainText('This page needs JavaScript');
  await expect(page.getByRole('heading', { name: 'What a committee does' })).toBeAttached();
  await context.close();
});
