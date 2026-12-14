import { describe, expect, test } from 'vitest';
import { shareCard, shareSheet, shareText } from './share-card';

const who = { name: 'Alex <Placeholder>', party: 'Democrat', seat: 'XX-01', chamber: 'H' as const };

describe('shareText', () => {
  test('names the member, the verdict and the percent', () => {
    expect(shareText(who, 92)).toBe('Alex <Placeholder>: EARNED IT, 92% match with how I rated real bills. Check yours:');
    expect(shareText(who, 60).includes('ON NOTICE')).toBe(true);
    expect(shareText(who, 10).includes('NOT FOR YOU')).toBe(true);
  });
});

describe('shareCard', () => {
  test('shows the stamp and percent, escapes the name, and carries no answers', () => {
    const html = shareCard(who, 92, 4);
    expect(html.includes('EARNED')).toBe(true);
    expect(html.includes('Matches you: 92%')).toBe(true);
    expect(html.includes('Alex &#60;Placeholder&#62;')).toBe(true);
    expect(html.includes('You supported')).toBe(false);
  });
  test('carries the why sentence with every chip closed', () => {
    const html = shareCard({ ...who, mark: 'clean', aipac_cents: 0 }, 92, 4);
    expect(html).toContain('<b>Earned it:</b>');
    expect(html).toContain('took no corporate PAC or AIPAC money this term');
    expect(html).not.toContain('aria-expanded="true"');
    expect(html.match(/class="figs" id="share-why-[a-z]+" hidden/g)?.length).toBe(3);
  });
  test('the sheet has a Share button', () => {
    expect(shareSheet(who, 50, 2).html.includes('id="share-go"')).toBe(true);
  });
});
