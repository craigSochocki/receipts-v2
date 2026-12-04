import { z } from 'astro/zod';

const cents = z.number().int();
const count = z.number().int();

export const moneySchema = z.object({
  through: z.string(),
  kinds: z.array(
    z.object({
      kind: z.string(),
      description: z.string(),
      transactions: count,
      total_cents: cents,
    }),
  ),
});
export type Money = z.infer<typeof moneySchema>;

const spotlightRow = z.object({
  name: z.string(),
  candidate_id: z.string(),
  party: z.string(),
  state: z.string(),
  seat: z.string(),
  aipac_cents: cents,
  udp_for_cents: cents,
  udp_against_cents: cents,
  corporate_pac_cents: cents,
  contributions_cents: cents,
  ie_for_cents: cents,
  ie_against_cents: cents,
});

export const spotlightsSchema = z.object({
  contributions: z.array(spotlightRow.extend({ total_cents: cents })),
  ie_for: z.array(spotlightRow.extend({ total_cents: cents })),
  ie_against: z.array(spotlightRow.extend({ total_cents: cents })),
  aipac: z.array(
    spotlightRow.extend({ own_cents: cents, earmarked_cents: cents }),
  ),
  udp: z.array(
    spotlightRow.extend({ for_cents: cents, against_cents: cents }),
  ),
  paid: z.array(spotlightRow.extend({ paid_cents: cents })),
  paid_total_cents: cents,
  counts: z.object({
    contributions: count,
    ie_for: count,
    ie_against: count,
    aipac: count,
    udp: count,
    paid: count,
  }),
});
export type Spotlights = z.infer<typeof spotlightsSchema>;
export type PaidItem = Spotlights['paid'][number];

const vocabularyMember = z.object({
  code: z.string(),
  label: z.string(),
  description: z.string(),
});

export const vocabulariesSchema = z.record(
  z.string(),
  z.array(vocabularyMember),
);
export type Vocabularies = z.infer<typeof vocabulariesSchema>;

export const candidatesSchema = z.array(
  z.object({
    office: z.string(),
    in_file: count,
    running_2026: count,
  }),
);
export type Candidates = z.infer<typeof candidatesSchema>;
