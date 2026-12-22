import { expect, test } from '@playwright/test';

// A placeholder story file standing in for a published snapshot; not real filings.
function seat(i: number, party: string | null) {
  return {
    seat: `XX-${i}`, party, caucus: null, name: party ? `Placeholder ${i}` : null, candidate_id: null, basis: 'sworn',
    money_matched: false, current_mark: null, current_years: null, career_mark: null,
  };
}

const story = {
  schema: 'story/2', filed_thru: '2026-11-30', summary_as_of: null, results_as_of: null,
  figures: [], parties: [], individual_cents: null, committee_cents: null, blocs: [], credits: [],
  congresses: [
    { congress: 120, chamber: 'H', seats: [seat(1, 'Democrat'), seat(2, 'Republican'), seat(3, null)], figures: [] },
    { congress: 120, chamber: 'S', seats: [seat(4, 'Independent')], figures: [] },
  ],
};

// Placeholder money for two of the placeholder seats.
function money(seatName: string, chamber: string, individual: number | null, committee: number | null) {
  return {
    chamber, seat: seatName, party: null, caucus: null, name: null, candidate_id: null, blocs: [],
    individual_itemized_cents: individual, individual_unitemized_cents: null, aipac_earmark_cents: null, committee_contributions_cents: committee, current_mark: null, career_mark: null,
  };
}

const explore = {
  schema: 'explore/1', filed_thru: '2026-11-30', summary_as_of: null, congress: 120, figures: [],
  seats: [money('XX-1', 'H', 100_000_00, 20_000_00), money('XX-2', 'H', 10_000_00, 90_000_00), money('XX-4', 'S', null, null)],
};

async function serveStory(page: import('@playwright/test').Page, withMoney = false) {
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: story });
    if (withMoney && path === '/data/2026-12-07/explore.json') return route.fulfill({ json: explore });
    return route.fulfill({ status: 404, body: '' });
  });
}

test.use({ viewport: { width: 390, height: 844 } });

test('the home page opens on two doors, indexable, with the filing date and a way back to the older pages', async ({ page }) => {
  await serveStory(page);
  await page.goto('/');
  await expect(page.getByText('Who funds Congress?')).toBeVisible();
  await expect(page.getByText('Does my politician deserve another term?')).toBeVisible();
  await expect(page.locator('#filed-thru')).toHaveText('Filed thru 11/30/2026');
  await expect(page.locator('meta[name="robots"]')).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'Candidates' })).toHaveAttribute('href', '/candidates');
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the home page welcomes back a visitor who has rated bills, and states what it stands on', async ({ page }) => {
  await serveStory(page);
  await page.addInitScript(() => localStorage.setItem('receipts.ratings.v1', JSON.stringify({ a: 'support', b: 'skip' })));
  await page.goto('/');
  await expect(page.locator('#door-two-text')).toContainText('You have rated 2 bills.');
  await expect(page.getByText('Every dollar comes from FEC filings, to the cent.')).toBeVisible();
  await expect(page.getByRole('link', { name: 'How we know' })).toHaveAttribute('href', '/receipts/app/method');
});

test('the theme switch forces dark, keeps the choice across a reload, and goes back to the phone setting', async ({ page }) => {
  await serveStory(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Dark', exact: true }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.getByRole('button', { name: 'Match my phone' }).click();
  await expect(page.locator('html')).not.toHaveAttribute('data-theme', /.*/);
});

test('the How we know page states the stamp cut-offs and the glossary', async ({ page }) => {
  await serveStory(page);
  await page.goto('/receipts/app/method.html');
  await expect(page.getByRole('heading', { name: 'How we know' })).toBeVisible();
  await expect(page.getByText('Earned it above 85')).toBeVisible();
  await expect(page.getByText('Dark money')).toBeVisible();
});

test('the funding story draws one dot per seat and shades them by party at step 3', async ({ page }) => {
  await serveStory(page);
  await page.goto('/receipts/app/story.html');
  const dots = page.locator('#story-picture circle');
  await expect(dots).toHaveCount(4);
  await expect(dots.first()).toHaveClass('seat-plain');
  await page.locator('.step[data-step="2"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 3 of 11');
  await expect(dots.nth(0)).toHaveClass('seat-dem');
  await expect(dots.nth(1)).toHaveClass('seat-rep');
  await expect(dots.nth(2)).toHaveClass('seat-empty');
  await expect(dots.nth(3)).toHaveClass('seat-other');
  await expect(page.getByText('House: 1 Democratic, 1 Republican, 1 not decided yet.', { exact: false })).toBeVisible();
});

test('without the money file the story stops after the party step', async ({ page }) => {
  await serveStory(page);
  await page.goto('/receipts/app/story.html');
  await expect(page.locator('#story-picture circle')).toHaveCount(4);
  await expect(page.locator('.step[data-step]')).toHaveCount(3);
});

test('the money steps size dots by what each seat raised and split people from committees', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/story.html');
  await expect(page.locator('.step[data-step]')).toHaveCount(11);
  await page.locator('.step[data-step="3"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 4 of 11');
  await expect(page.locator('#story-big')).toHaveText('$220,000');
  await page.locator('.step[data-step="5"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 6 of 11');
  const dots = page.locator('#story-picture circle');
  await expect(dots.nth(0)).toHaveClass('seat-dem hollow');
  await expect(dots.nth(1)).toHaveClass('seat-rep');
  await expect(dots.nth(3)).toHaveClass('seat-empty');
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the bloc steps label their placeholders and pack the groups', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/story.html');
  await page.locator('.step[data-step="6"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 7 of 11');
  await expect(page.locator('#story-picture')).toHaveClass(/dim/);
  await expect(page.getByText('Step 7 of 11 · coming soon')).toBeVisible();
  await page.locator('.step[data-step="7"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 8 of 11');
  await expect(page.locator('#story-labels text')).toHaveCount(2);
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the explore screen lights up the seats that match its chips', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/explore.html');
  const dots = page.locator('#explore-figure circle');
  await expect(dots).toHaveCount(4);
  await expect(page.locator('#explore-count')).toHaveText('4 seats. Pick chips to light up the seats that match.');
  await expect(page.getByLabel('Ask the records')).toBeVisible();
  await page.getByRole('button', { name: 'Republican' }).click();
  await expect(page.locator('#explore-count')).toHaveText('1 of 4 seats match.');
  await expect(page.getByRole('button', { name: 'Republican' })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('#explore-figure circle.off')).toHaveCount(3);
  await expect(page.locator('#explore-members .lr')).toHaveCount(1);
  await expect(page.locator('#explore-members')).toContainText('Placeholder 2');
  await page.getByRole('button', { name: 'Clear' }).click();
  await expect(page.locator('#explore-figure circle.off')).toHaveCount(0);
  await expect(page.locator('#explore-members .lr')).toHaveCount(4);
  await expect(dots.nth(0)).toHaveClass('seat-dem');
  const colorBy = page.getByRole('group', { name: 'Color by' });
  await colorBy.getByRole('button', { name: 'Clean', exact: true }).click();
  await expect(colorBy.getByRole('button', { name: 'Clean', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(dots.nth(0)).toHaveClass('seat-empty');
  await expect(page.locator('#explore-key')).toContainText('4 outline: no money filed');
  await colorBy.getByRole('button', { name: 'Dirty', exact: true }).click();
  await expect(colorBy.getByRole('button', { name: 'Dirty', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('#explore-key')).toContainText('Darker means more corporate PAC and AIPAC money');
  await page.getByRole('group', { name: 'Mark' }).getByRole('button', { name: 'Dirty', exact: true }).click();
  await expect(page.locator('#explore-count')).toHaveText('No seats match these chips.');
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the Donors tab ranks donors and opens a donor hub', async ({ page }) => {
  await serveStory(page, true);
  await page.route('**/data/2026-12-07/donors**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/donors.json')) {
      return route.fulfill({
        json: {
          schema: 'donors/1', filed_thru: '2026-11-30', donor_count: 1,
          donors: [{ committee_id: 'C00000001', name: 'Placeholder PAC', blocs: [], given_cents: 50_000_00, recipient_count: 1 }],
        },
      });
    }
    return route.fulfill({
      json: {
        schema: 'donor/1', committee_id: 'C00000001', name: 'Placeholder PAC', blocs: [], filed_thru: '2026-11-30',
        figures: [{ key: 'given_cents', label: 'Given', value: 50_000_00 }],
        recipients: [{ candidate_id: 'H6XX01001', display_name: 'Placeholder 1', amount_cents: 50_000_00, contribution_count: 1 }],
      },
    });
  });
  await page.goto('/receipts/app/explore.html');
  await page.getByRole('tab', { name: 'Donors' }).click();
  await expect(page.getByRole('tab', { name: 'Donors' })).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('#explore-members')).toBeHidden();
  await page.getByRole('button', { name: /Placeholder PAC/ }).click();
  await expect(page.locator('#explore-donors svg.hub circle')).toHaveCount(1);
  await expect(page.locator('#explore-donors a.lr')).toHaveCount(1);
  await page.getByRole('button', { name: '‹ All donors' }).click();
  await expect(page.locator('#explore-donors .donor-open')).toHaveCount(1);
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('the last story step asks the question and links to the verdict page', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/story.html');
  await page.locator('.step[data-step="10"]').scrollIntoViewIfNeeded();
  await expect(page.locator('#story-stepno')).toHaveText('Step 11 of 11');
  await page.getByRole('link', { name: 'Find out ›' }).click();
  await expect(page.getByRole('heading', { name: 'Does my politician deserve another term?' })).toBeVisible();
});

// Placeholder swipe cards, not real bills.
function swipeCard(rank: number) {
  return {
    rank, card_key: `119-hr-${rank}`, card_kind: 'bill', bill_key: `119-hr-${rank}`, title: `Placeholder Act ${rank} (record)`,
    short_title: `Placeholder Act ${rank}`, summary_first_sentence: 'This bill changes a placeholder.',
    congressgov_url: 'https://www.congress.gov/bill/119th-congress/house-bill/1', chambers: 'house', margin_pct: 2,
    last_vote_date: '2026-03-01', reason: 'House voted 216 to 214; 1 funder lobbied on it', amendment_purpose: null,
    rolls: [], blocs: [], funders: [{ client_name: 'PLACEHOLDER CORP', filing_count: 1, filings: [] }],
  };
}

async function serveVerdict(page: import('@playwright/test').Page, cards: number) {
  const verdict = {
    schema: 'verdict/1', filed_thru: '2026-03-01', lobbying_retrieved_on: null,
    cards: Array.from({ length: cards }, (_, i) => swipeCard(i + 1)),
  };
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/verdict.json') return route.fulfill({ json: verdict });
    return route.fulfill({ status: 404, body: '' });
  });
}

test('the rater asks for a member first, then runs continuously past five with no round break', async ({ page }) => {
  await serveVerdict(page, 7);
  await page.goto('/receipts/app/verdict.html');
  await expect(page.getByText('First, who are we scoring?')).toBeVisible();
  await page.getByRole('button', { name: 'Skip for now' }).click();
  await expect(page.getByText('Bill 1 of 7')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Placeholder Act 1' })).toBeVisible();
  await page.getByText('The full record ›').click();
  await expect(page.getByText('Funders who lobbied on it: PLACEHOLDER CORP.')).toBeVisible();
  await page.getByRole('button', { name: 'Support' }).click();
  await page.getByRole('button', { name: 'Oppose' }).click();
  await page.getByRole('button', { name: 'Skip' }).click();
  await expect(page.getByText('Bill 4 of 7')).toBeVisible();
  await page.reload();
  await page.getByRole('button', { name: 'Skip for now' }).click();
  await expect(page.getByText('Bill 4 of 7')).toBeVisible();
  await page.getByRole('button', { name: 'Support' }).click();
  await page.getByRole('button', { name: 'Support' }).click();
  await expect(page.getByRole('button', { name: /Your verdict is ready/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Placeholder Act 6' })).toBeVisible();
  await page.getByRole('button', { name: 'Support' }).click();
  await expect(page.getByRole('heading', { name: 'Placeholder Act 7' })).toBeVisible();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('with no cards published the rating page says when to check back', async ({ page }) => {
  await serveVerdict(page, 0);
  await page.goto('/receipts/app/verdict.html');
  await expect(page.getByText('fill in once the lobbying filings and votes are published')).toBeVisible();
});

test('after rating, the visitor picks a member and sees the verdict, then turns the money dial', async ({ page }) => {
  const cards = Array.from({ length: 2 }, (_, i) => ({
    ...swipeCard(i + 1), rolls: [{ roll: `119-2-H-${i + 1}`, chamber: 'H', kind: 'passage', yea: 216, nay: 214 }],
  }));
  const pickStory = {
    ...story,
    congresses: [
      { congress: 120, chamber: 'H', seats: [{ ...seat(1, 'Democrat'), candidate_id: 'H0XX00001', name: 'Alex Placeholder' }], figures: [] },
      { congress: 120, chamber: 'S', seats: [], figures: [] },
    ],
  };
  const votes = {
    schema: 'member-votes/1', candidate_id: 'H0XX00001', bioguide_id: 'X000001', filed_thru: null,
    votes: [{ roll: '119-2-H-1', position: 'yes' }, { roll: '119-2-H-2', position: 'yes' }], procedural: [],
    funding: {
      score: 80, reason: null, years: '2025-2026', corporate_pac_cents: 20_000_00, aipac_cents: 0, udp_for_cents: 0,
      total_raised_cents: 100_000_00,
    },
  };
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/latest') return route.fulfill({ json: { snapshot: '2026-12-07' } });
    if (path === '/data/2026-12-07/verdict.json') {
      return route.fulfill({ json: { schema: 'verdict/1', filed_thru: null, lobbying_retrieved_on: null, cards } });
    }
    if (path === '/data/2026-12-07/story.json') return route.fulfill({ json: pickStory });
    if (path === '/data/2026-12-07/member-votes/H0XX00001.json') return route.fulfill({ json: votes });
    if (path === '/data/2026-12-07/roll-calls.json') {
      return route.fulfill({
        json: {
          schema: 'roll-calls/1', filed_thru: null,
          roll_calls: [1, 2].map((n) => ({
            roll: `119-2-H-${n}`, congress: 119, session: 2, chamber: 'H', roll_number: n, vote_date: '2026-03-01', question: 'On Passage',
            result: 'Passed', swipe_kind: 'passage', bill_key: `119-hr-${n}`, document: null, title: null, amendment_purpose: null,
            yea: 216, nay: 214, present: 0, not_voting: 0, source_url: `https://clerk.example/roll${n}`,
          })),
        },
      });
    }
    return route.fulfill({ status: 404, body: '' });
  });
  await page.goto('/receipts/app/verdict.html');
  await page.getByLabel(/Type your House member/).fill('alex');
  await page.getByRole('button', { name: /Alex Placeholder/ }).click();
  await expect(page.getByText('Scoring: Alex Placeholder')).toBeVisible();
  await page.getByRole('button', { name: 'Support' }).click();
  await page.getByRole('button', { name: 'Oppose' }).click();
  await expect(page.getByText('Verdict score: 60.5 of 100')).toBeVisible(); // votes 50 x 65% + funding 80 x 35%
  await expect(page.getByText('50, weighted 65%')).toBeVisible();
  await expect(page.getByRole('img', { name: 'On notice' })).toBeVisible();
  await page.getByText('Make it yours').click();
  await page.getByRole('radio', { name: /Not at all/ }).check();
  await expect(page.getByText('Verdict score: 50 of 100')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.getByRole('button', { name: 'Share my receipt' }).click();
  await expect(page.getByRole('dialog')).toContainText('The card is the verdict only.');
  await page.keyboard.press('Escape');
  await page.reload();
  await expect(page.getByText('Verdict score: 50 of 100')).toBeVisible();
  await page.getByText('Bills you rated', { exact: true }).click();
  await page.getByRole('link', { name: /Placeholder Act 1/ }).click();
  await expect(page.getByText('You chose: Support.')).toBeVisible();
  await expect(page.getByText('Voted yes')).toBeVisible();
  await expect(page.getByRole('link', { name: 'House roll call 1' })).toHaveAttribute('href', 'https://clerk.example/roll1');
  await expect(page.getByText('PLACEHOLDER CORP')).toBeVisible();
});

test('Start over clears the ratings and the picked member', async ({ page }) => {
  await serveVerdict(page, 3);
  await page.goto('/receipts/app/verdict.html');
  await page.getByRole('button', { name: 'Skip for now' }).click();
  await expect(page.getByRole('button', { name: 'Start over' })).toBeHidden();
  await page.getByRole('button', { name: 'Support' }).click();
  await page.getByRole('button', { name: 'Start over' }).click();
  await page.getByRole('button', { name: 'Skip for now' }).click();
  await expect(page.getByText('Bill 1 of 3')).toBeVisible();
});

test('the Bills tab lists decided bills with their votes and Upcoming lists the House schedule', async ({ page }) => {
  await serveStory(page, true);
  await page.route('**/data/**', (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/data/2026-12-07/verdict.json') {
      return route.fulfill({
        json: { schema: 'verdict/1', filed_thru: null, lobbying_retrieved_on: null, cards: [swipeCard(1)] },
      });
    }
    if (path === '/data/2026-12-07/upcoming.json') {
      return route.fulfill({
        json: {
          schema: 'upcoming/1', filed_thru: '2099-01-05',
          items: [{
            week_date: '2099-01-05', category: 'rule', legis_num: 'H.R. 9991', bill_key: '119-hr-9991', floor_text: 'Placeholder Floor Act',
            source_url: 'https://docs.house.gov/x.xml', title: 'Placeholder Floor Act', short_title: null,
            summary_first_sentence: 'This bill changes a floor placeholder.', sponsor_name: 'Pat Placeholder', sponsor_party: 'Democrat',
            sponsor_state: 'MI', cosponsor_count: 2, latest_action: null, latest_action_on: null, congressgov_url: 'https://www.congress.gov/bill/1',
          }],
        },
      });
    }
    return route.fallback();
  });
  await page.goto('/receipts/app/explore.html');
  await page.getByRole('tab', { name: 'Bills' }).click();
  await expect(page.getByText('Placeholder Act 1')).toBeVisible();
  await expect(page.getByText('Poll support and each funder')).toBeVisible();
  await page.getByText('Placeholder Act 1').click();
  await expect(page.getByText('PLACEHOLDER CORP')).toBeVisible();
  await page.getByRole('button', { name: 'Upcoming' }).click();
  await expect(page.getByText('Week of 01/05/2099')).toBeVisible();
  await page.getByText('Placeholder Floor Act').click();
  await expect(page.getByText('Sponsor: Pat Placeholder (D-MI) · 2 cosponsors')).toBeVisible();
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(width).toBeLessThanOrEqual(390);
});

test('a link with ?tab=donors opens the Donors tab', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/explore.html?tab=donors');
  await expect(page.getByRole('tab', { name: 'Donors' })).toHaveAttribute('aria-selected', 'true');
});

test('a term in a story caption opens its definition in a sheet that Escape closes', async ({ page }) => {
  await serveStory(page, true);
  await page.goto('/receipts/app/story.html');
  await page.locator('.step[data-step="7"] .term').first().click();
  const sheet = page.getByRole('dialog');
  await expect(sheet).toBeVisible();
  await expect(sheet).toContainText('A political action committee');
  await page.keyboard.press('Escape');
  await expect(sheet).toBeHidden();
});
