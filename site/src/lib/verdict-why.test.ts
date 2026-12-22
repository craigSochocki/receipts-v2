import { describe, expect, test } from 'vitest';
import { renderWhy, toggleClaim } from './verdict-why';

const funding = {
  score: 90, reason: null, years: '2025-2026', corporate_pac_cents: 5_000_00, aipac_cents: 0, udp_for_cents: 0,
  total_raised_cents: 50_000_00,
};
const input = { verdict: 'earned' as const, final: { matches: 3, counted: 4 }, procedural: { matches: 1, counted: 1 }, funding };

describe('the why-the-stamp sentence', () => {
  test('leads with the stamp\'s words', () => {
    expect(renderWhy(input, 'w')).toContain('<b>Earned it:</b>');
    expect(renderWhy({ ...input, verdict: 'notice' }, 'w')).toContain('<b>On notice:</b>');
    expect(renderWhy({ ...input, verdict: 'not_for_you' }, 'w')).toContain('<b>Not for you:</b>');
  });

  test('the votes claim counts final and procedural votes, and unfolds each', () => {
    const html = renderWhy(input, 'w');
    expect(html).toContain('voted your way 4 of 5 times');
    expect(html).toContain('<span>Final votes</span><span>3 of 4 your way</span>');
    expect(html).toContain('<span>Procedural votes</span><span>1 of 1 your way</span>');
  });

  test('the money claim gives the tracked money and unfolds the figures behind the funding score', () => {
    const html = renderWhy(input, 'w');
    expect(html).toContain('had $5,000 in corporate PAC and AIPAC money');
    expect(html).toContain('<span>Total raised</span><span>$50,000</span>');
    expect(renderWhy({ ...input, funding: { ...funding, corporate_pac_cents: 0 } }, 'w')).toContain('had no corporate PAC or AIPAC money');
  });

  test('a claim with no data is left out, and with none there is no sentence', () => {
    const none = { matches: 0, counted: 0 };
    expect(renderWhy({ ...input, funding: null }, 'w')).not.toContain('money');
    expect(renderWhy({ ...input, final: none, procedural: none }, 'w')).not.toContain('voted your way');
    expect(renderWhy({ verdict: 'none', final: none, procedural: none, funding: null }, 'w')).toBe('');
  });

  test('starts with every chip closed', () => {
    const html = renderWhy(input, 'share');
    expect(html.match(/aria-expanded="false"/g)?.length).toBe(2);
    expect(html).not.toContain('aria-expanded="true"');
    expect(html.match(/class="figs" id="share-[a-z]+" hidden/g)?.length).toBe(2);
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
    expect(renderWhy(input, 'w')).toMatch(/aria-controls="w-money">[^<]*<span class="arr" aria-hidden="true">›<\/span><\/button><div class="figs" id="w-money" hidden>/);
  });
});
