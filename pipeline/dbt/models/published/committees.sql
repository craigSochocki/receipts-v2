-- One row per candidate committee, under the candidate ID that owns it (see int_linkages).
-- Joint fundraising committees (J) are left out: their money is shared among candidates.
-- A committee linked as both P and A is listed as P.
select
    owner_candidate_id as candidate_id,
    max(office) as office,
    committee_id,
    max(designation) as designation,
    max(linked_candidate_count) > 1 as has_other_candidate_ids
from {{ ref('int_linkages') }}
group by owner_candidate_id, committee_id
