import { z } from 'astro/zod';

const cents = z.number().int();
const count = z.number().int();

const moneyKind = z.object({
  kind: z.string(),
  description: z.string(),
  transactions: count,
  total_cents: cents,
});

export const moneySchema = z.object({
  through: z.string(),
  kinds: z.array(moneyKind),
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

const totalRow = spotlightRow.extend({ total_cents: cents });

const aipacRow = spotlightRow.extend({
  own_cents: cents,
  earmarked_cents: cents,
});

const udpRow = spotlightRow.extend({
  for_cents: cents,
  against_cents: cents,
});

const paidRow = spotlightRow.extend({ paid_cents: cents });

const spotlightCounts = z.object({
  contributions: count,
  ie_for: count,
  ie_against: count,
  aipac: count,
  udp: count,
  paid: count,
});

export const spotlightsSchema = z.object({
  contributions: z.array(totalRow),
  ie_for: z.array(totalRow),
  ie_against: z.array(totalRow),
  aipac: z.array(aipacRow),
  udp: z.array(udpRow),
  paid: z.array(paidRow),
  paid_total_cents: cents,
  counts: spotlightCounts,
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

const officeCount = z.object({
  office: z.string(),
  in_file: count,
  running_2026: count,
});

export const candidatesSchema = z.array(officeCount);
export type Candidates = z.infer<typeof candidatesSchema>;
