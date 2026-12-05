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

export const sourcesSchema = z.array(
  z.object({
    source: z.string(),
    url: z.string(),
    rows: count,
    updated: z.string(),
  }),
);
export type Sources = z.infer<typeof sourcesSchema>;

export const committeeTypesSchema = z.array(
  z.object({
    type: z.string(),
    description: z.string(),
    committees: count,
  }),
);
export type CommitteeTypes = z.infer<typeof committeeTypesSchema>;

export const linkagesSchema = z.array(
  z.object({
    designation: z.string(),
    description: z.string(),
    linkages: count,
  }),
);
export type Linkages = z.infer<typeof linkagesSchema>;

const joinCounts = z.object({
  ballot_rows: count,
  matched: count,
  staged: count,
  unmatched: count,
});

const primaryRace = z.object({
  race_id: z.string(),
  title: z.string(),
  party: z.string(),
  results: z.array(
    z.object({
      name: z.string(),
      candidate_id: z.string().nullable(),
      votes: count,
      won: z.boolean(),
    }),
  ),
});

const benefitRow = z.object({
  name: z.string(),
  candidate_id: z.string(),
  party: z.string(),
  state: z.string(),
  seat: z.string(),
  won: z.boolean().nullable(),
  inferred: z.boolean(),
  runoff: z.boolean(),
  share_pct: z.string().nullable(),
  aipac_cents: cents,
  udp_for_cents: cents,
  udp_against_cents: cents,
  corporate_pac_cents: cents,
  contributions_cents: cents,
  ie_for_cents: cents,
  ie_against_cents: cents,
  total_cents: cents,
  benefit_cents: cents,
  benefit_opponents: z.array(z.string()),
  benefit_only: z.boolean(),
  top_contributor: z.object({ name: z.string(), cents: cents }).nullable(),
});

export const resultsSchema = z.object({
  table: z.array(benefitRow),
  primaries: z.array(
    z.object({
      state: z.string(),
      join: joinCounts,
      races: z.array(primaryRace),
    }),
  ),
});
export type Results = z.infer<typeof resultsSchema>;
export type BenefitRow = Results['table'][number];

const rosterRow = z.object({
  name: z.string(),
  filed_name: z.string(),
  candidate_id: z.string(),
  state: z.string(),
  seat: z.string(),
  party: z.string(),
  committee: z.string().nullable(),
  aipac_own_cents: z.number(),
  aipac_earmarked_cents: z.number(),
  aipac_cents: z.number(),
  udp_for_cents: z.number(),
  udp_against_cents: z.number(),
  corporate_pac_cents: z.number(),
  contributions_cents: z.number(),
  ie_for_cents: z.number(),
  ie_against_cents: z.number(),
});

export const rosterSchema = z.array(rosterRow);
