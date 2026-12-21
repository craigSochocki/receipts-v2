import { escapeHtml } from './member-receipt';

export const isZip = (query: string) => /^\d{5}$/.test(query.trim());

// The screen files use 00 for at-large House seats. The ZIP files and geocoder use AL.
export const districtId = (seat: string) => seat.replace(/-00$/, '-AL');

export async function zipDistricts(congress: number, zip: string, fetcher: typeof fetch = fetch): Promise<string[] | null> {
  if (!isZip(zip)) return null;
  const code = zip.trim();
  const response = await fetcher(`/zip-districts/${congress}/${code.slice(0, 3)}.json`);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`ZIP file ${code.slice(0, 3)}: ${response.status}`);
  const file: Record<string, string[]> = await response.json();
  return file[code] ?? null;
}

export function districtChoices(
  seats: { seat: string; name: string | null }[], districts: string[], where: string,
): string {
  const rows = districts.map((id) => {
    const member = seats.find((s) => districtId(s.seat) === id);
    const name = member?.name ? ' · ' + escapeHtml(member.name) : '';
    return `<button class="rate" type="button" data-district="${escapeHtml(id)}">${escapeHtml(id)}${name}</button>`;
  });
  return `<p class="sm">${escapeHtml(where)} spans ${districts.length} House districts. Pick the one you live in.</p>` +
    `<div class="district-choices">${rows.join('')}</div>`;
}
