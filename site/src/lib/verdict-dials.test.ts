import { expect, test } from 'vitest';
import { DIALS_KEY, defaultDials, readDials, renderDials } from './verdict-dials';

const NONE = { health: 0, guns: 0, immigration: 0, economy: 0, democracy: 0 };

test('the house settings are money at A lot and every issue at its middle', () => {
  expect(DIALS_KEY).toBe('receipts.dials.v1');
  expect(defaultDials()).toEqual({ money: 'a_lot', issues: { health: 2, guns: 2, immigration: 2, economy: 2, democracy: 2 } });
});

test('stored settings come back, and anything unreadable falls back to the house setting', () => {
  expect(readDials(JSON.stringify({ money: 'decisive', issues: { guns: 4 } })))
    .toEqual({ money: 'decisive', issues: { ...defaultDials().issues, guns: 4 } });
  for (const text of [null, '', 'null', '3', '{"money":"all"}', '{"issues":{"guns":9}}', '{"issues":{"guns":"4"}}']) {
    expect(readDials(text)).toEqual(defaultDials());
  }
});

test('the panel shows each stop with its weight, the current settings and how many rated bills a dial covers', () => {
  const html = renderDials(defaultDials(), { ...NONE, guns: 3 });
  expect(html).toContain('value="a_lot" checked');
  expect(html).toContain("It's decisive".replace("'", '&#39;'));
  expect(html).toContain('<b>55%</b>');
  expect(html).toContain('Guns <span class="xs mut">3 rated</span>');
  expect(html.match(/type="range"/g)?.length).toBe(5);
});
