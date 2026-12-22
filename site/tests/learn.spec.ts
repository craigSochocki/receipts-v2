import { readdirSync, readFileSync } from 'node:fs';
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

// Start the course as if the earlier play steps were already won.
async function openCourseAt(page: import('@playwright/test').Page, passed: number[]) {
  await page.addInitScript((saved) => {
    if (!sessionStorage.getItem('seeded')) {
      localStorage.setItem('receipts.learn-course.v1', saved);
      sessionStorage.setItem('seeded', '1');
    }
  }, JSON.stringify({ passed, jumpedTo: null, toys: {} }));
  await openCourse(page);
}

// Every voting district in the real ZIP files, held by placeholder members; not a published snapshot.
const zipFiles = new URL('../public/zip-districts/120/', import.meta.url);
const districts = [...new Set(readdirSync(zipFiles).flatMap((file) =>
  Object.values(JSON.parse(readFileSync(new URL(file, zipFiles), 'utf8')) as Record<string, string[]>).flat()))]
  .filter((id) => !/^(DC|PR)/.test(id)).sort();
const story = {
  schema: 'story/2', filed_thru: null,
  congresses: [{ congress: 120, chamber: 'H', figures: [], seats: districts.map((id) => ({ seat: id.replace('-AL', '-00'), name: `Placeholder ${id}` })) }],
};

async function serveSeats(page: import('@playwright/test').Page) {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: story });
    return route.fulfill({ status: 404, body: '' });
  });
}

async function lookUp(page: import('@playwright/test').Page, zip: string) {
  await page.getByLabel('Zip code').fill(zip);
  await page.getByRole('button', { name: 'Light up my rep' }).click();
}

async function findRep(page: import('@playwright/test').Page) {
  await serveSeats(page);
  await lookUp(page, '10001');
}

// The pinned picture's House dots drawn in the reader's color.
const lit = (page: import('@playwright/test').Page) =>
  page.locator('#pic [data-k^="hs"][fill="var(--you)"]').evaluateAll((dots) => dots.map((dot) => dot.getAttribute('data-k')));

test('find your rep: a real zip lights its own seat and opens the course', async ({ page }) => {
  expect(districts).toHaveLength(435);
  await openCourse(page);
  const step = page.locator('[data-n="105"]');
  await step.evaluate((el) => el.scrollIntoView());
  await expect(page.locator('[data-n="106"]')).toBeHidden();
  await lookUp(page, '123');
  await expect(page.getByText('Type a 5-digit zip code.')).toBeVisible();
  await findRep(page);
  await expect(step).toContainText('Placeholder NY-12 (NY-12). Your 2 senators from NY are lit too.');
  await expect(page.locator('[data-n="106"]')).toBeVisible();
  await expect(step.locator('.ph-tag')).toHaveCount(0);
  await expect(page.locator('.cap')).toHaveText('Your rep and your 2 senators');
  expect(await lit(page)).toEqual([`hs${districts.indexOf('NY-12')}`]);
});

test('find your rep: a zip that spans districts asks which one before lighting a seat', async ({ page }) => {
  await serveSeats(page);
  await openCourse(page);
  const step = page.locator('[data-n="105"]');
  await step.evaluate((el) => el.scrollIntoView());
  await lookUp(page, '60614');
  await expect(step).toContainText('60614 spans 2 House districts. Pick the one you live in.');
  await expect(page.locator('[data-n="106"]')).toBeHidden();
  await expect(page.locator('.cap')).toHaveText('435 members of the House');
  expect(await lit(page)).toEqual([]);
  await step.getByRole('button', { name: 'IL-07' }).click();
  await expect(step).toContainText('Placeholder IL-07 (IL-07)');
  expect(await lit(page)).toEqual([`hs${districts.indexOf('IL-07')}`]);
});

test('find your rep: a zip not on the map lights nothing, and can be skipped', async ({ page }) => {
  await serveSeats(page);
  await openCourse(page);
  await lookUp(page, '00000');
  const step = page.locator('[data-n="105"]');
  await expect(step).toContainText('We couldn’t place 00000 in a House district.');
  await expect(page.locator('[data-n="106"]')).toBeHidden();
  await step.getByRole('button', { name: 'Skip for now' }).click();
  await expect(page.locator('[data-n="106"]')).toBeVisible();
  expect(await lit(page)).toEqual([]);
});

test('find your rep: a failed load says so and can be tried again', async ({ page }) => {
  await page.route('**/data/**', (route) => route.fulfill({ status: 500, body: '' }));
  await openCourse(page);
  await lookUp(page, '10001');
  await expect(page.getByText('The lookup didn’t load. Check your connection and try again.')).toBeVisible();
  await findRep(page);
  await expect(page.locator('[data-n="105"]')).toContainText('Placeholder NY-12 (NY-12)');
});

test('push a bill: the committee needs the change, and the scroll waits for each stop', async ({ page }) => {
  await openCourse(page);
  await findRep(page);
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
  await findRep(page);
  await page.getByRole('button', { name: /Fix potholes faster/ }).click();
  const committee = page.locator('[data-n="3"]');
  await committee.evaluate((el) => el.scrollIntoView());
  await expect(page.locator('.cap')).toHaveText(/0 of 3 asked/);
  // A click would first scroll the pinned dot "into view" and move the course; dispatch it in place.
  await page.locator('#pic [data-m="c0"]').dispatchEvent('click');
  await expect(committee.locator('.why')).toContainText('Committee member 1: Yes.');
  await expect(page.locator('.cap')).toHaveText('1 of 3 asked, 1 yes so far. Need 2.');
});

test('be the Speaker: three slots, and losing the job means a retry', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9]);
  const week = page.locator('[data-n="11"]');
  await week.evaluate((el) => el.scrollIntoView());
  await expect(page.locator('.cap')).toHaveText('0 of 3 slots used. 9 upset.');
  for (const name of ['Your bill', 'Post office name', 'Border funding']) await page.locator(`#pic [aria-label="${name}"]`).dispatchEvent('click');
  await week.getByRole('button', { name: 'Run the week' }).click();
  await expect(week.getByText('6 upset. You lost the job.')).toBeVisible();
  await expect(page.locator('[data-n="12"]')).toBeHidden();
  await week.getByRole('button', { name: 'Retry the week' }).click();
  for (const name of ['Your bill', 'Farm aid', 'Tax cut']) await page.locator(`#pic [aria-label="${name}"]`).dispatchEvent('click');
  await week.getByRole('button', { name: 'Run the week' }).click();
  await expect(week.getByText('You kept the job. Keep scrolling.')).toBeVisible();
  await expect(page.locator('[data-n="12"]')).toContainText('Your bill got a vote.');
});

// Made-up roll calls standing in for a published snapshot; not real votes.
const rolls = (roll_calls: object[]) => ({ schema: 'votes/1', filed_thru: '2026-01-07', roll_calls });
const split = {
  congress: 119, session: 2, chamber: 'H', roll_number: 7, vote_date: '2026-01-07', question: 'On Passage',
  result: 'Passed', legis_num: 'H R 9999', description: 'Placeholder Act', yea: 5, nay: 4, present: 0, not_voting: 0,
  by_party: [{ party: 'D', yea: 1, nay: 4, present: 0, not_voting: 0 }, { party: 'R', yea: 4, nay: 0, present: 0, not_voting: 0 }],
  source_url: 'https://clerk.house.gov/evs/2026/roll007.xml',
};

test('whip, then the record: the closest vote where someone broke ranks', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/votes.json') return route.fulfill({ json: rolls([split]) });
    return route.fulfill({ status: 404, body: '' });
  });
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15]);
  const whip = page.locator('[data-n="16"]');
  await whip.evaluate((el) => el.scrollIntoView());
  await page.locator('#pic [data-w="5"]').dispatchEvent('click');
  await whip.getByRole('button', { name: 'Offer a favor (2 left)' }).click();
  await page.locator('#pic [data-w="6"]').dispatchEvent('click');
  await whip.getByRole('button', { name: 'Apply pressure' }).click();
  await whip.getByRole('button', { name: 'Hold the vote' }).click();
  await expect(whip.getByText('Passed with 6 of your 9. Keep scrolling.')).toBeVisible();
  const real = page.locator('[data-n="17"]');
  await expect(real).toContainText('On Passage (H R 9999: Placeholder Act): Passed, 5 to 4.');
  await expect(real).toContainText('1 Democrat voted against most of their party');
  await expect(real.getByRole('link', { name: 'The official vote record' })).toHaveAttribute('href', split.source_url);
});

test('the record step keeps its placeholder when the votes cannot load', async ({ page }) => {
  await page.route('**/data/**', (route) => route.fulfill({ status: 404, body: '' }));
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16]);
  await expect(page.locator('[data-n="17"] .ph-tag')).toBeVisible();
});

test('be the member: every vote costs something, and the check reveals from the roll calls', async ({ page }) => {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/votes.json') return route.fulfill({ json: rolls([split]) });
    return route.fulfill({ status: 404, body: '' });
  });
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19]);
  const vote = page.locator('[data-n="20"]');
  await vote.evaluate((el) => el.scrollIntoView());
  await vote.getByRole('button', { name: 'Vote yes' }).click();
  await expect(vote.getByText('You sided with your district.')).toBeVisible();
  await expect(page.locator('.cap')).toHaveText('Hollow bar = a pull you went against');
  const check = page.locator('[data-n="22"]');
  await check.getByRole('button', { name: 'The party' }).click();
  await expect(check).toContainText('In the 1 roll calls in the latest published record');
  await expect(check).toContainText('Democrats 80%, Republicans 100%');
});

test('follow a dollar: four stops to a match, then the check opens the rest of the course', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22]);
  const dollar = page.locator('[data-n="23"]');
  await dollar.evaluate((el) => el.scrollIntoView());
  await page.locator('#pic [aria-label="PAC"]').dispatchEvent('click');
  await expect(dollar.getByText('A donor gives $500 to a PAC.')).toBeVisible();
  await dollar.getByRole('button', { name: 'Next stop' }).click();
  await dollar.getByRole('button', { name: 'Next stop' }).click();
  await expect(dollar.getByText('A match, not proof of why.')).toBeVisible();
  await expect(page.locator('[data-n="800"]')).toBeHidden();
  await page.locator('[data-n="25"]').getByRole('button', { name: 'No' }).click();
  await expect(page.locator('[data-n="800"]')).toBeAttached();
  await expect(page.locator('[data-n="800"]')).not.toHaveAttribute('hidden', '');
});

test('read the floor: the real clip stops at each motion for a guess', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const clip = page.locator('[data-n="161"]');
  await clip.evaluate((el) => el.scrollIntoView());
  await expect(clip.getByRole('link', { name: 'The full debate' })).toHaveAttribute('href', /govinfo\.gov/);
  await clip.getByRole('button', { name: 'Start the clip' }).click();
  for (let i = 0; i < 3; i++) await clip.getByRole('button', { name: 'Next line' }).click();
  await expect(clip.getByText('Mr. Graves just reserved the balance of his time. What happens next?')).toBeVisible();
  await clip.getByRole('button', { name: 'The other side gets its turn' }).click();
  await expect(clip.getByText(/^Right\. Reserving saves the minutes left/)).toBeVisible();
  await expect(page.locator('.cap')).toHaveText('Mr. Graves (Missouri) is speaking');
});

test('a level 2 choice says what it led to', async ({ page }) => {
  await openCourse(page);
  await page.getByRole('link', { name: 'Level 4' }).click();
  const toy = page.locator('[data-n="1022"]');
  await toy.evaluate((el) => el.scrollIntoView());
  await toy.getByRole('button', { name: 'Talk two signers out of it' }).click();
  await expect(toy.getByText('The petition falls to 3')).toBeVisible();
  await expect(page.locator('.cap')).toHaveText('Your choice');
});

test('level 4: cloture with the change, and the newest real cloture vote under it', async ({ page }) => {
  const cloture = { ...split, chamber: 'S', roll_number: 9, question: 'On the Cloture Motion', legis_num: 'S 9999', source_url: 'https://www.senate.gov/placeholder.htm' };
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/votes.json') return route.fulfill({ json: rolls([split, cloture]) });
    return route.fulfill({ status: 404, body: '' });
  });
  await openCourse(page);
  await page.getByRole('link', { name: 'Level 4' }).click();
  const toy = page.locator('[data-n="1041"]');
  await toy.evaluate((el) => el.scrollIntoView());
  await toy.getByRole('button', { name: 'Call the cloture vote' }).click();
  await expect(toy.getByText('5 to 4. A majority, but short of 6.')).toBeVisible();
  await toy.getByRole('button', { name: 'Make the change' }).click();
  await toy.getByRole('button', { name: 'Call the cloture vote' }).click();
  await expect(toy.getByText('Cloture passes, 6 to 3.')).toBeVisible();
  await expect(toy).toContainText('From the record: Senate, 2026-01-07. On the Cloture Motion (S 9999: Placeholder Act): Passed, 5 to 4.');
  await expect(page.locator('[data-n="1043"] .ph-tag')).toBeVisible();
});

test('chapter 2: run for the seat in a safe district', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="203"]');
  await toy.evaluate((el) => el.scrollIntoView());
  await toy.getByRole('button', { name: 'Safe for your party' }).click();
  await toy.getByRole('button', { name: 'Play to the middle' }).click();
  await expect(toy.getByText('You lose the primary, 3 to 6. You would have won the general.')).toBeVisible();
});

test('chapter 3: only one path can hide where the money came from', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="303"]');
  await toy.evaluate((el) => el.scrollIntoView());
  for (const name of ['Gift to the campaign', 'Gift through a PAC', 'Outside group']) await toy.getByRole('button', { name }).click();
  await expect(toy.getByText('Only the last one can hide where the money came from.')).toBeVisible();
});

test('chapter 4: a budget that pleases too few shuts the government', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="403"]');
  await toy.evaluate((el) => el.scrollIntoView());
  for (let i = 0; i < 4; i++) await toy.getByRole('button', { name: 'More for Defense' }).click();
  await toy.getByRole('button', { name: 'Hit the deadline' }).click();
  await expect(toy.getByText('Only 3 yes. The deadline passes')).toBeVisible();
  await expect(page.locator('.cap')).toHaveText('5 blocks left, 3 of 9 yes');
  await toy.getByRole('button', { name: 'Try again' }).click();
  await expect(page.locator('.cap')).toHaveText('9 blocks left, 0 of 9 yes');
});

test('chapter 5: the override needs the change', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="503"]');
  await toy.evaluate((el) => el.scrollIntoView());
  await toy.getByRole('button', { name: 'Call the override' }).click();
  await expect(toy.getByText('Not enough: House 7, Senate 5.')).toBeVisible();
  await toy.getByRole('button', { name: 'Make the change' }).click();
  await toy.getByRole('button', { name: 'Call the override' }).click();
  await expect(toy.getByText('Overridden.')).toBeVisible();
});

test('chapter 6: sorting who handles what', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="603"]');
  await toy.evaluate((el) => el.scrollIntoView());
  for (const [i, level] of ['Local', 'State', 'Federal', 'Local', 'Federal', 'Federal'].entries()) await toy.locator('.row').nth(i).getByRole('button', { name: level }).click();
  await expect(toy.getByText('5 of 6 right.')).toBeVisible();
  await expect(toy.getByText("It's state")).toBeVisible();
});

test('chapter 7: weighing a reform is labeled a placeholder', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  const toy = page.locator('[data-n="703"]');
  await toy.evaluate((el) => el.scrollIntoView());
  await toy.getByRole('button', { name: 'Term limits' }).click();
  await expect(toy.getByText('Supporters say:')).toBeVisible();
  await toy.getByRole('button', { name: 'Some' }).click();
  await expect(toy.getByText('Noted. The reveal goes here')).toBeVisible();
  await expect(toy.locator('.ph-tag')).toBeVisible();
});

test('every toy step is ported: no stub is left', async ({ page }) => {
  await openCourseAt(page, [105, 1, 3, 4, 9, 11, 15, 16, 19, 20, 22, 23, 25]);
  await expect(page.getByText('is being ported from the prototype')).toHaveCount(0);
});

test("the app nav's Learn link opens /learn", async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('navigation', { name: 'The app' }).getByRole('link', { name: 'Learn' })).toHaveAttribute('href', '/learn');
});
