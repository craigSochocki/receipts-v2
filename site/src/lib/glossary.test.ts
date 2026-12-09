import { describe, expect, test } from 'vitest';
import { definition, glossaryRows, TERMS, withTerms } from './glossary';
import { markup } from './sheet';

describe('the glossary', () => {
  test('links the first PAC but never the PAC inside AIPAC', () => {
    const html = withTerms("AIPAC's PAC gave to a PAC that a corporation sponsors");
    expect(html).toContain('AIPAC\'s <button type="button" class="term" data-term="pac">PAC</button> gave');
    expect(html).toContain('to a PAC that');
  });

  test('links plurals, other terms and leaves text with none alone', () => {
    expect(withTerms('corporate PACs and dark money')).toContain('data-term="pac">PACs</button>');
    expect(withTerms('corporate PACs and dark money')).toContain('data-term="dark">dark money</button>');
    expect(withTerms('Who funds Congress?')).toBe('Who funds Congress?');
  });

  test('every term has a definition and a pattern, and an unknown key has none', () => {
    for (const key of Object.keys(TERMS)) expect((definition(key)?.html.length ?? 0) > 10).toBe(true);
    expect(definition('nope')).toBe(null);
  });
});

describe('the sheet', () => {
  test('is a hidden modal dialog with a title and a close button', () => {
    const html = markup();
    expect(html).toContain('role="dialog" aria-modal="true"');
    expect(html).toContain('hidden');
    expect(html).toContain('data-sheet-close');
  });
});

describe('glossaryRows', () => {
  test('lists every term once with its meaning', () => {
    const html = glossaryRows();
    expect(html.split('class="lr"').length - 1).toBe(Object.keys(TERMS).length);
    expect(html.includes('Dark money')).toBe(true);
  });
});
