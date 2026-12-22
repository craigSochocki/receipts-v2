-- The procedural votes that count in the verdict's votes factor, as a published table, archived each night and
-- loaded into D1 for the ask box. The rule lives in rules/rrl/votes.rrl and its model is generated from it in the
-- rules layer (rules/models/factors/scored_procedural_votes.sql); this only publishes what that model found. A
-- procedural vote that does not count has no row (Craig, Dec 22, 2026).
select
    chamber,
    cast(congress as bigint) as congress,
    cast(session as bigint) as session,
    cast(roll_number as bigint) as roll_number,
    bill_key,
    bioguide_id,
    kind,
    side,
    cast(weight as decimal(5, 2)) as weight
from {{ ref('scored_procedural_votes') }}
