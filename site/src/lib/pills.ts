// The pill kinds: each mark or outcome's CSS class and label.
// One owner for these names, shared by the pill components and
// the roster script.
export const PILLS: Record<string, [string, string]> = {
  aipac: ['pill-aipac', 'AIPAC'],
  target: ['pill-target', 'UDP TARGET'],
  corp: ['pill-corp', '$$$'],
  clean: ['pill-clean', 'CLEAN'],
  won: ['pill-won', 'Won'],
  lost: ['pill-lost', 'Lost'],
};
