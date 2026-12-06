-- A member's committees are the ones the linkage file ties to them as principal (P) or authorized (A).
-- Joint fundraising committees (J) are left out: their money is shared among candidates.
select distinct
    linkages.candidate_id,
    linkages.committee_id,
    linkages.designation
from {{ ref('stg_fec__linkages') }} as linkages
inner join {{ ref('stg_fec__candidates') }} as candidates using (candidate_id)
where candidates.office = 'H'
    and linkages.candidate_election_year = {{ var('cycle') }}
    and linkages.designation in ('P', 'A')
