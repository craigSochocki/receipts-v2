// The theme switch (the prototype's Theme chips): match the phone, or force light or dark. The choice is kept in this
// browser under one key; "system" removes it. A small inline script in the layout applies it before the page paints.

export type Theme = 'system' | 'light' | 'dark';

export const THEME_KEY = 'receipts-theme';
export const THEMES: { theme: Theme; label: string }[] = [
  { theme: 'system', label: 'Match my phone' },
  { theme: 'light', label: 'Light' },
  { theme: 'dark', label: 'Dark' },
];

export function readTheme(stored: string | null): Theme {
  return stored === 'light' || stored === 'dark' ? stored : 'system';
}

export function applyTheme(root: HTMLElement, theme: Theme): void {
  if (theme === 'system') delete root.dataset.theme;
  else root.dataset.theme = theme;
}

export function renderThemeSwitch(current: Theme): string {
  return '<span class="kick">Theme</span> ' + THEMES.map(({ theme, label }) =>
    `<button type="button" class="chip" data-theme-choice="${theme}" aria-pressed="${theme === current}">${label}</button>`,
  ).join(' ');
}

// Wires the switch inside `box`; storage that is blocked still changes the theme until the page closes.
export function initThemeSwitch(box: HTMLElement, root: HTMLElement = document.documentElement): void {
  const read = (): Theme => {
    try {
      return readTheme(localStorage.getItem(THEME_KEY));
    } catch {
      return readTheme(root.dataset.theme ?? null);
    }
  };
  const draw = (): void => {
    box.innerHTML = renderThemeSwitch(readTheme(root.dataset.theme ?? null));
  };
  applyTheme(root, read());
  draw();
  box.addEventListener('click', (event) => {
    const choice = (event.target as HTMLElement).closest<HTMLElement>('[data-theme-choice]')?.dataset.themeChoice;
    if (choice !== 'system' && choice !== 'light' && choice !== 'dark') return;
    applyTheme(root, choice);
    try {
      if (choice === 'system') localStorage.removeItem(THEME_KEY);
      else localStorage.setItem(THEME_KEY, choice);
    } catch {
      // Not kept past this page.
    }
    draw();
  });
}
