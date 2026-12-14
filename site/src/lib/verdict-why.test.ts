import { describe, expect, test } from 'vitest';
import { renderWhy, toggleClaim } from './verdict-why';

const notClean = { verdict: 'earned' as const, mark: 'not_clean', aipac_cents: 5_000_00 };

describe('the why-the-stamp sentence', () => {
  test('leads with the stamp\'s words', () => {
    expect(renderWhy(notClean, 'w')).toContain('<b>Earned it:</b>');
    expect(renderWhy({ ...notClean, verdict: 'notice' }, 'w')).toContain('<b>On notice:</b>');
    expect(renderWhy({ ...notClean, verdict: 'not_for_you' }, 'w')).toContain('<b>Not for you:</b>');
  });

  test('labels claims without data PLACEHOLDER and gives them no figures', () => {
    const html = renderWhy(notClean, 'w');
    expect(html).toContain('kept – of – promises <span class="ph">PLACEHOLDER</span>');
    expect(html).toContain('sided with voters – of – times when funders disagreed <span class="ph">PLACEHOLDER</span>');
    expect(html).not.toMatch(/kept \d+ of \d+ promises/);
  });

  test('the money claim reads the Clean mark and unfolds the AIPAC figure and ladder placeholder', () => {
    const html = renderWhy(notClean, 'w');
    expect(html).toContain(', and <button type="button" class="claim" data-claim aria-expanded="false" aria-controls="w-money">kept corporate PAC or AIPAC money this term');
    expect(html).toContain('$5,000');
    expect(html).toContain('Money ladder rung');
    expect(renderWhy({ ...notClean, mark: 'clean', aipac_cents: 0 }, 'w')).not.toContain("AIPAC's PAC this cycle");
  });

  test('leaves the money claim out when there is no mark', () => {
    const html = renderWhy({ ...notClean, mark: null }, 'w');
    expect(html).not.toContain('money this term');
    expect(html).toContain('promises <span class="ph">PLACEHOLDER</span><span class="arr" aria-hidden="true">›</span></button><div class="figs" id="w-promises" hidden>');
  });

  test('starts with every chip closed', () => {
    const html = renderWhy(notClean, 'share');
    expect(html.match(/aria-expanded="false"/g)?.length).toBe(3);
    expect(html).not.toContain('aria-expanded="true"');
    expect(html.match(/class="figs" id="share-[a-z]+" hidden/g)?.length).toBe(3);
  });

  test('a tap opens the claim and a second tap closes it', () => {
    const attributes: Record<string, string> = { 'aria-expanded': 'false' };
    const chip = { getAttribute: (name: string) => attributes[name] ?? null, setAttribute: (name: string, value: string) => { attributes[name] = value; } };
    const panel = { hidden: true };
    toggleClaim(chip, panel);
    expect([attributes['aria-expanded'], panel.hidden]).toEqual(['true', false]);
    toggleClaim(chip, panel);
    expect([attributes['aria-expanded'], panel.hidden]).toEqual(['false', true]);
  });

  test('each panel sits right after its chip, so it unfolds in place', () => {
    expect(renderWhy(notClean, 'w')).toContain('aria-controls="w-money">kept corporate PAC or AIPAC money this term<span class="arr" aria-hidden="true">›</span></button><div class="figs" id="w-money" hidden>');
  });
});
