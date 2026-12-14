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

// Astro drops an island's ssr attribute once it has hydrated; toys only answer taps after that.
async function openCourse(page: import('@playwright/test').Page) {
  await page.goto('/learn');
  await expect(page.locator('astro-island[ssr]')).toHaveCount(0);
}

test('push a bill: the committee needs the change, and the scroll waits for each stop', async ({ page }) => {
  await openCourse(page);
  await expect(page.locator('[data-n="2"]')).toBeHidden();
  await page.getByRole('button', { name: /Library cards for every kid/ }).click();
  await expect(page.locator('[data-n="2"]')).toBeVisible();
  await expect(page.locator('[data-n="4"]')).toBeHidden();

  const committee = page.locator('[data-n="3"]');
  await committee.evaluate((el) => el.scrollIntoView());
  await committee.getByRole('button', { name: 'Call the vote' }).click();
  await expect(committee.getByText('Failed, 1 to 2.')).toBeVisible();
  await committee.getByRole('button', { name: 'Change the bill' }).click();
  await committee.getByRole('button', { name: 'Call the vote' }).click();
  await expect(committee.getByText('Passed, 2 to 1. Keep scrolling.')).toBeVisible();
  await expect(page.locator('[data-n="4"]')).toBeVisible();

  await page.reload();
  await expect(page.locator('[data-n="4"]')).toBeVisible();
});

test('push a bill: tapping a member in the picture tells how they vote and why', async ({ page }) => {
  await openCourse(page);
  await page.getByRole('button', { name: /Fix potholes faster/ }).click();
  const committee = page.locator('[data-n="3"]');
  await committee.evaluate((el) => el.scrollIntoView());
  await expect(page.locator('.cap')).toHaveText(/0 of 3 asked/);
  // A click would first scroll the pinned dot "into view" and move the course; dispatch it in place.
  await page.locator('#pic [data-m="c0"]').dispatchEvent('click');
  await expect(committee.locator('.why')).toContainText('Committee member 1: Yes.');
  await expect(page.locator('.cap')).toHaveText('1 of 3 asked, 1 yes so far. Need 2.');
});

test('be the speaker: three party bills keep the job and open the rest', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('receipts.learn-course.v1', JSON.stringify({ passed: [1, 3, 4, 9] })));
  await openCourse(page);
  await expect(page.locator('[data-n="12"]')).toBeHidden();
  const week = page.locator('[data-n="11"]');
  await week.evaluate((el) => el.scrollIntoView());
  await expect(page.locator('.cap')).toHaveText('0 of 3 slots used. 9 upset.');
  for (const bill of ['tax', 'farm', 'bord']) await page.locator(`#pic [data-p="${bill}"]`).dispatchEvent('click');
  await expect(page.locator('.cap')).toHaveText('3 of 3 slots used. 2 upset.');
  await week.getByRole('button', { name: 'Run the week' }).click();
  await expect(week.getByText('You kept the job. Keep scrolling.')).toBeVisible();
  await expect(page.locator('[data-n="12"]')).toContainText('Your bill sat in the pile.');
});
