-- The clean marks as a published table, archived each night and loaded into D1 for the ask box.
-- DuckDB sums to HUGEINT, so the cents are cast to the contract's bigint.
-- The rule itself lives in rules/models/clean/clean_marks.sql; this only publishes what it found.
select
    congress,
    candidate_id,
    mark_kind,
    years,
    cast(corporate_pac_kept_cents as bigint) as corporate_pac_kept_cents,
    cast(aipac_kept_cents as bigint) as aipac_kept_cents,
    cast(refunded_cents as bigint) as refunded_cents,
    cast(udp_for_cents as bigint) as udp_for_cents,
    cast(outside_for_cents as bigint) as outside_for_cents,
    cast(outside_against_opponents_cents as bigint) as outside_against_opponents_cents,
    cast(party_outside_cents as bigint) as party_outside_cents,
    mark,
    reasons,
    rule
from {{ ref('clean_marks') }}
