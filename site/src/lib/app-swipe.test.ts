import { describe, expect, test } from 'vitest';
import { nextCard, ratedCount, readRatings, renderCard, renderProgress, renderRound, type AmendmentExplainerEntries, type ExplainerEntries } from './app-swipe';
import type { SwipeCard } from './screens.generated';

// Placeholder cards, not real bills.
function card(rank: number, overrides: Partial<SwipeCard> = {}): SwipeCard {
  return {
    rank, card_key: `119-hr-${rank}`, card_kind: 'bill', bill_key: `119-hr-${rank}`, title: `Placeholder Act ${rank} (record)`,
    short_title: `Placeholder Act ${rank}`, summary_first_sentence: 'This bill changes a placeholder.',
    issue: null, congressgov_url: 'https://www.congress.gov/bill/119th-congress/house-bill/1', chambers: 'both', margin_pct: 2,
    last_vote_date: '2026-03-01', reason: 'House voted 216 to 214; 2 funders lobbied on it', amendment_purpose: null,
    amendment_key: null,
    rolls: [], blocs: [], funders: [
      { client_name: 'A CORP', filing_count: 1, filings: [] }, { client_name: 'B CORP', filing_count: 1, filings: [] },
    ],
    ...overrides,
  };
}

describe('the rating cards', () => {
  test('a card names the bill, what it does, credited, and who lobbied without saying for or against', () => {
    const html = renderCard(card(1), 1, 5);
    expect(html).toContain('Bill 1 of 5');
    expect(html).toContain('<h2>Placeholder Act 1</h2>');
    expect(html).toContain('This bill changes a placeholder.');
    expect(html).toContain('Summary by the Congressional Research Service.');
    expect(html).toContain('Funders who lobbied on it: A CORP, B CORP.');
    expect(html).toContain('A filing shows who lobbied, not which side they took.');
    expect(html).toContain('data-rate="support"');
    expect(html).toContain('data-rate="oppose"');
    expect(html).toContain('data-rate="skip"');
  });

  test('a card with no summary says so, never blank', () => {
    expect(renderCard(card(1, { summary_first_sentence: null }), 1, 5)).toContain('No summary yet.');
  });

  test('an amendment card is named for its bill and shows the amendment purpose', () => {
    const html = renderCard(card(1, { card_kind: 'amendment', amendment_purpose: 'To add a placeholder.' }), 1, 5);
    expect(html).toContain('<h2>Amendment to Placeholder Act 1</h2>');
    expect(html).toContain('To add a placeholder.');
  });

  test('many funders are cut to three and counted', () => {
    const funders = ['A', 'B', 'C', 'D', 'E'].map((name) => ({ client_name: name, filing_count: 1, filings: [] }));
    expect(renderCard(card(1, { funders }), 1, 5)).toContain('A, B, C and 2 more');
  });

  test('a bill link is only an https one, and markup in a title is escaped', () => {
    const html = renderCard(card(1, { congressgov_url: 'javascript:alert(1)', short_title: '<b>x</b>' }), 1, 5);
    expect(html).not.toContain('javascript:');
    expect(html).toContain('&#60;b&#62;x&#60;/b&#62;');
  });
});

describe('the plain-English block', () => {
  const published = {
    status: 'published' as const,
    plain_english: 'In plain words, this bill changes a placeholder.',
    if_it_passes: 'If it passes: the placeholder takes effect.',
    short_line: 'Changes a placeholder, in plain words.',
    question: null,
    note: null,
    source: 'CRS summary',
    source_hash: 'a'.repeat(64),
  };
  const entries: ExplainerEntries = {
    '119-hr-1': published,
    '119-hr-2': { status: 'held', source_hash: 'b'.repeat(64) },
    '119-hr-4': { status: 'not_available', source_hash: 'c'.repeat(64) },
  };

  test('a published rendering sits plain-first, verbatim, with the short disclosure', () => {
    const html = renderCard(card(1), 1, 5, entries);
    expect(html).toContain('In plain English');
    expect(html).toContain('In plain words, this bill changes a placeholder.');
    expect(html).toContain('If it passes: the placeholder takes effect.');
    expect(html.split('If it passes:')).toHaveLength(2);
    expect(html).toContain('Plain-English rendering of the official summary.');
    expect(html.indexOf('In plain English')).toBeLessThan(html.indexOf('Summary by the Congressional Research Service.'));
  });

  test('a disclosure names a source that is not the CRS summary', () => {
    const other: ExplainerEntries = { '119-hr-1': { ...published, source: 'bill text' } };
    expect(renderCard(card(1), 1, 5, other)).toContain('Plain-English rendering of the bill text.');
  });

  test('a fallback rendering names its fallback source on the card', () => {
    const fromText: ExplainerEntries = { '119-hr-1': { ...published, source: 'bill text' } };
    expect(renderCard(card(1), 1, 5, fromText)).toContain(
      'Plain-English rendering of the bill text.',
    );
    const fromDocument: ExplainerEntries = {
      '119-hr-1': { ...published, source: 'document it acts on' },
    };
    expect(renderCard(card(1), 1, 5, fromDocument)).toContain(
      'Plain-English rendering of the document it acts on.',
    );
  });

  test('markup in a rendering is escaped', () => {
    const marked: ExplainerEntries = { '119-hr-1': { ...published, plain_english: '<b>not bold</b>' } };
    const html = renderCard(card(1), 1, 5, marked);
    expect(html).not.toContain('<b>not bold</b>');
    expect(html).toContain('&#60;b&#62;not bold&#60;/b&#62;');
  });

  test('a held rendering shows the note and never a block', () => {
    const html = renderCard(card(2), 2, 5, entries);
    expect(html).toContain('held for review, so it isn’t shown');
    expect(html).toContain('The official summary here is the record.');
    expect(html).not.toContain('class="plain"');
  });

  test('one text layer: a published face never stacks the CRS sentence on top of the rendering', () => {
    const html = renderCard(card(1), 1, 5, entries);
    expect(html.split('This bill changes a placeholder.')).toHaveLength(2);
    expect(html.indexOf('This bill changes a placeholder.')).toBeGreaterThan(html.indexOf('class="record"'));
  });

  test('one text layer: a held or absent face wears the CRS sentence once, and its record does not repeat it', () => {
    for (const html of [renderCard(card(2), 2, 5, entries), renderCard(card(3), 3, 5, entries)]) {
      expect(html.split('This bill changes a placeholder.')).toHaveLength(2);
      expect(html.indexOf('This bill changes a placeholder.')).toBeLessThan(html.indexOf('class="record"'));
    }
  });

  test('the full record holds the funders paragraph, the disclaimer and the bill link', () => {
    const html = renderCard(card(1), 1, 5, entries);
    expect(html).toContain('<summary>The full record ›</summary>');
    expect(html).toContain('Funders who lobbied on it: A CORP, B CORP.');
    expect(html).toContain('A filing shows who lobbied, not which side they took.');
    expect(html).toContain('Read the bill on Congress.gov ›');
  });

  test('the card face carries one compact metadata line: the reason and who lobbied', () => {
    const html = renderCard(card(1), 1, 5, entries);
    expect(html).toContain('House voted 216 to 214; 2 funders lobbied on it. Lobbied on by A CORP, B CORP.');
  });

  test('no entry, not_available, and a screen that did not load all render the card as today', () => {
    expect(renderCard(card(3), 3, 5, entries)).toBe(renderCard(card(3), 3, 5));
    expect(renderCard(card(4), 4, 5, entries)).toBe(renderCard(card(4), 4, 5));
    expect(renderCard(card(1), 1, 5, null)).toBe(renderCard(card(1), 1, 5));
  });

  test('a published rendering carries the flag button, with the bill and source hash only', () => {
    const html = renderCard(card(1), 1, 5, entries);
    expect(html).toContain('This rendering looks wrong');
    expect(html).toContain('data-flag');
    expect(html).toContain('data-bill="119-hr-1"');
    expect(html).toContain(`data-hash="${'a'.repeat(64)}"`);
  });

  test('a massive rendering shows its intro, its pieces as a list, then the if-it-passes line', () => {
    const massive: ExplainerEntries = {
      '119-hr-1': {
        status: 'published',
        plain_english: 'A package law that changes many programs at once.',
        if_it_passes: 'If it passes: the pieces below take effect.',
        short_line: 'A package law, in plain words.',
        main_pieces: ['Taxes: the earlier rates stay.', 'Medicaid: less federal money.'],
        question: null,
        note: null,
        source: 'CRS summary',
        source_hash: 'a'.repeat(64),
      },
    };
    const html = renderCard(card(1), 1, 5, massive);
    expect(html).toContain('<li>Taxes: the earlier rates stay.</li>');
    expect(html).toContain('<li>Medicaid: less federal money.</li>');
    expect(html.indexOf('A package law that changes')).toBeLessThan(html.indexOf('<li>Taxes'));
    expect(html.indexOf('<li>Medicaid')).toBeLessThan(html.indexOf('If it passes: the pieces below'));
    expect(html).toContain('data-flag');
  });

  test('an ordinary rendering has no pieces list', () => {
    expect(renderCard(card(1), 1, 5, entries)).not.toContain('<li>');
  });

  test('a held or absent rendering has no flag button, and neither do the ratings rows', () => {
    expect(renderCard(card(2), 2, 5, entries)).not.toContain('data-flag');
    expect(renderCard(card(3), 3, 5, entries)).not.toContain('data-flag');
    const cards = [card(1)];
    expect(renderRound(cards, { '119-hr-1': 'support' }, entries)).not.toContain('data-flag');
  });

  test('a ratings row carries the short line only for a published rendering', () => {
    const cards = [card(1), card(2)];
    const ratings = { '119-hr-1': 'support' as const, '119-hr-2': 'oppose' as const };
    const html = renderRound(cards, ratings, entries);
    expect(html).toContain('Changes a placeholder, in plain words.');
    expect(html.split('xs mut')).toHaveLength(2);
    expect(renderRound(cards, ratings)).not.toContain('Changes a placeholder');
  });
});

describe('consequence headlines', () => {
  const CRA_TITLE = 'Providing for congressional disapproval under chapter 8 of title 5, United States Code, of the rule submitted by the Bureau of Land Management relating to "Montana Land Rule".';
  const undoCard = (overrides: Partial<SwipeCard> = {}): SwipeCard => card(104, {
    card_key: '119-hjres-104', bill_key: '119-hjres-104', title: CRA_TITLE, short_title: null, ...overrides,
  });
  const headlineEntries: ExplainerEntries = {
    '119-hjres-104': {
      status: 'published',
      plain_english: 'In plain words, this bill changes a placeholder.',
      if_it_passes: 'If it passes: the placeholder takes effect.',
      short_line: 'Changes a placeholder, in plain words.',
      headline: 'Allow coal leasing in eastern Montana',
      question: null,
      note: null,
      source: 'CRS summary',
      source_hash: 'a'.repeat(64),
    },
  };

  test('a headline card wears the consequence, the mechanism kick, and the official title in its record', () => {
    const html = renderCard(undoCard(), 21, 263, headlineEntries);
    expect(html).toContain('<h2>Allow coal leasing in eastern Montana</h2>');
    expect(html).toContain('H.J.Res. 104 · Overturns a Bureau of Land Management rule');
    expect(html).not.toContain('Bill 21 of 263');
    expect(html).toContain('Official title: Providing for congressional disapproval');
    expect(html).toContain('relating to &#34;Montana Land Rule&#34;.');
    // The plain block and the flag are untouched underneath the headline.
    expect(html).toContain('In plain words, this bill changes a placeholder.');
    expect(html).toContain('data-flag');
  });

  test('a held or absent rendering gets no headline: the rewrite is the face', () => {
    const held: ExplainerEntries = { '119-hjres-104': { status: 'held', source_hash: 'b'.repeat(64) } };
    for (const html of [renderCard(undoCard(), 21, 263, held), renderCard(undoCard(), 21, 263, null)]) {
      expect(html).toContain('<h2>Overturn the Bureau of Land Management&#39;s rule: Montana Land Rule</h2>');
      expect(html).toContain('Bill 21 of 263');
      expect(html).not.toContain('Allow coal leasing in eastern Montana');
    }
  });

  test('the ratings rows name the headline the visitor judged', () => {
    const html = renderRound([undoCard()], { '119-hjres-104': 'support' }, headlineEntries);
    expect(html).toContain('Allow coal leasing in eastern Montana');
    expect(html).toContain('Support');
  });
});

describe('the bill as a question', () => {
  const asked: ExplainerEntries = {
    '119-hr-1': {
      status: 'published',
      plain_english: 'In plain words, this bill changes a placeholder.',
      if_it_passes: 'If it passes: the placeholder takes effect.',
      short_line: 'Changes a placeholder, in plain words.',
      question: 'Change the <b>placeholder</b>?',
      note: 'It covers every placeholder.',
      source: 'CRS summary',
      source_hash: 'a'.repeat(64),
    },
  };

  test('the question is the face, the note sits under it, and the bill is named above it', () => {
    const html = renderCard(card(1), 1, 5, asked);
    expect(html).toContain('<h2>Change the &#60;b&#62;placeholder&#60;/b&#62;?</h2>');
    expect(html).toContain('<p class="note">It covers every placeholder.</p>');
    expect(html).toContain('H.R. 1 · Placeholder Act 1');
    expect(html).not.toContain('Bill 1 of 5');
  });

  test('the longer words fold, while the disclosure and the flag stay on the face', () => {
    const html = renderCard(card(1), 1, 5, asked);
    const fold = html.indexOf('More on what it does ›');
    expect(fold).toBeGreaterThan(html.indexOf('data-flag'));
    expect(fold).toBeGreaterThan(html.indexOf('Plain-English rendering of the official summary.'));
    expect(html.indexOf('In plain words, this bill')).toBeGreaterThan(fold);
    expect(html.indexOf('If it passes:')).toBeGreaterThan(fold);
    expect(html).toContain('Official title: ');
  });

  test('a ratings row shows the question that was rated and names the bill under it', () => {
    const html = renderRound([card(1)], { '119-hr-1': 'support' }, asked);
    expect(html).toContain('Change the &#60;b&#62;placeholder');
    expect(html).toContain('H.R. 1 · Placeholder Act 1');
    expect(html).not.toContain('Changes a placeholder, in plain words.');
  });

  test('an amendment card never wears its bill’s question', () => {
    expect(renderCard(card(1, { card_kind: 'amendment' }), 1, 5, asked)).toContain('Amendment to Placeholder Act 1');
  });
});

describe('the amendment plain-English block', () => {
  const amendments: AmendmentExplainerEntries = {
    '119-s-2360': {
      status: 'published',
      plain_english: 'The amendment bars a placeholder agency from using the money this bill provides.',
      short_line: 'Bars a placeholder agency from using the money.',
      source: "the amendment's official purpose",
      source_hash: 'd'.repeat(64),
    },
    '119-h-25': { status: 'held', source_hash: 'e'.repeat(64) },
  };
  const amendmentCard = (key: string) =>
    card(1, { card_kind: 'amendment', amendment_purpose: 'To do a placeholder thing.', amendment_key: key });

  test('a published amendment rendering shows what it changes, labeled with its source', () => {
    const html = renderCard(amendmentCard('119-s-2360'), 1, 5, null, amendments);
    expect(html).toContain('In plain English — what the amendment changes');
    expect(html).toContain('The amendment bars a placeholder agency from using the money this bill provides.');
    expect(html).toContain("Plain-English rendering of the amendment&#39;s official purpose.");
    // The amendment rendering is not the bill's: it carries no flag button of its own.
    expect(html).not.toContain('data-flag');
  });

  test('a House amendment rendering names the official description', () => {
    const house: AmendmentExplainerEntries = {
      '119-h-25': {
        status: 'published',
        plain_english: 'The amendment does a placeholder thing in the bill.',
        short_line: 'Does a placeholder thing.',
        source: "the amendment's official description",
        source_hash: 'f'.repeat(64),
      },
    };
    const html = renderCard(amendmentCard('119-h-25'), 1, 5, null, house);
    expect(html).toContain("Plain-English rendering of the amendment&#39;s official description.");
  });

  test('a held amendment rendering shows the note and never a block', () => {
    const html = renderCard(amendmentCard('119-h-25'), 1, 5, null, amendments);
    expect(html).toContain('a plain-English version of this amendment was held for review');
    expect(html).not.toContain('class="plain"');
  });

  test('an amendment card with no amendment entry renders as today, and its ratings row uses the amendment line', () => {
    expect(renderCard(amendmentCard('119-s-9999'), 1, 5, null, amendments)).toBe(
      renderCard(amendmentCard('119-s-9999'), 1, 5),
    );
    const cards = [amendmentCard('119-s-2360')];
    const html = renderRound(cards, { '119-hr-1': 'support' }, null, amendments);
    expect(html).toContain('Bars a placeholder agency from using the money.');
  });
});

describe('ratings', () => {
  test('stored ratings are read, and anything else is dropped', () => {
    expect(readRatings('{"a":"support","b":"maybe","c":"skip"}')).toEqual({ a: 'support', c: 'skip' });
    expect(readRatings('not json')).toEqual({});
    expect(readRatings(null)).toEqual({});
    expect(readRatings('[1]')).toEqual({});
  });

  test('the next card is the first unrated one in rank order, and a skip counts as rated', () => {
    const cards = [card(1), card(2), card(3)];
    expect(nextCard(cards, {})?.card_key).toBe('119-hr-1');
    expect(nextCard(cards, { '119-hr-1': 'skip' })?.card_key).toBe('119-hr-2');
    expect(nextCard(cards, { '119-hr-1': 'skip', '119-hr-2': 'support', '119-hr-3': 'oppose' })).toBe(null);
    expect(ratedCount(cards, { '119-hr-1': 'skip', 'old-card': 'support' })).toBe(1);
  });

  test('the end-of-list summary shows each choice and never a keep-swiping button', () => {
    const cards = [card(1), card(2)];
    const html = renderRound(cards, { '119-hr-1': 'support', '119-hr-2': 'skip' });
    expect(html).toContain('Placeholder Act 1');
    expect(html).toContain('Support');
    expect(html).toContain('That is every bill on the list for now.');
    expect(html).not.toContain('swipe-more');
  });

  test('the progress strip counts down to the verdict, then keeps it one tap away', () => {
    const cards = [card(1), card(2), card(3), card(4), card(5), card(6)];
    const early = renderProgress(cards, { '119-hr-1': 'support' }, null);
    expect(early).toContain('1 rated · 4 more to unlock your verdict');
    expect(early).toContain('id="member-pick"');
    expect(early).toContain('Your ratings so far (1)');
    const five = Object.fromEntries(cards.slice(0, 5).map((item) => [item.card_key, 'support' as const]));
    const ready = renderProgress(cards, five, 'Alex Placeholder');
    expect(ready).toContain('id="verdict-ready"');
    expect(ready).toContain('Scoring: Alex Placeholder');
    expect(ready).toContain('id="member-change-chip"');
    expect(renderProgress(cards, {}, null)).not.toContain('ratings-so-far');
  });
});
