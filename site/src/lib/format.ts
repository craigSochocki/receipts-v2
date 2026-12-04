// Ported from docs/site.js so the built pages format money and
// counts exactly as the live site does.
export function number(n: number): string {
  return n.toLocaleString('en-US');
}

export function money(cents: number): string {
  const sign = cents < 0 ? '-' : '';
  const dollars = Math.abs(cents) / 100;
  const text = dollars.toLocaleString('en-US', {
    minimumFractionDigits: Number.isInteger(dollars) ? 0 : 2,
    maximumFractionDigits: 2,
  });
  return sign + '$' + text;
}

export function longDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', {
    timeZone: 'UTC',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

export function moneyShort(cents: number): string {
  const dollars = cents / 100;
  if (Math.abs(dollars) >= 1_000_000_000) {
    return (dollars < 0 ? '-$' : '$') + (Math.abs(dollars) / 1_000_000_000).toFixed(1) + 'B';
  }
  if (Math.abs(dollars) >= 1_000_000) {
    return (dollars < 0 ? '-$' : '$') + (Math.abs(dollars) / 1_000_000).toFixed(1) + 'M';
  }
  return money(cents);
}
