import { describe, expect, test } from 'vitest';
import { readTheme, renderThemeSwitch } from './theme';

describe('readTheme', () => {
  test('keeps light and dark, and treats anything else as the phone setting', () => {
    expect(readTheme('light')).toBe('light');
    expect(readTheme('dark')).toBe('dark');
    expect(readTheme(null)).toBe('system');
    expect(readTheme('sepia')).toBe('system');
  });
});

describe('renderThemeSwitch', () => {
  test('presses only the current theme', () => {
    const html = renderThemeSwitch('dark');
    expect(html.includes('data-theme-choice="dark" aria-pressed="true"')).toBe(true);
    expect(html.includes('data-theme-choice="light" aria-pressed="false"')).toBe(true);
    expect(html.includes('data-theme-choice="system" aria-pressed="false"')).toBe(true);
  });
});
