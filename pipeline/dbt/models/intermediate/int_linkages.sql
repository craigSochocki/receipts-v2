-- Every principal (P) or authorized (A) linkage of a House or Senate candidate this cycle, with the one candidate ID
-- that owns the committee. FEC can link a committee to several candidate IDs, usually one person who filed
-- again for a new district or state. FEC's committee master (cm) names one candidate per committee, so that
-- ID owns the money; when cm names none of the linked IDs, the lowest linked ID does.
with linkages as (
    select distinct
        linkages.candidate_id,
        candidates.office,
        linkages.committee_id,
        linkages.designation
    from {{ ref('stg_fec__linkages') }} as linkages
    inner join {{ ref('stg_fec__candidates') }} as candidates using (cycle, candidate_id)
    where {{ current_cycle('linkages') }}
        and {{ current_cycle('candidates') }}
        and linkages.designation in ('P', 'A')
        and (
            (candidates.office = 'H' and linkages.candidate_election_year = {{ var('cycle') }})
            -- A senator not up this cycle (Sanders, election year 2030) still raises money now; FEC links
            -- their committee under the cycle's FEC election year, not the candidate's election year.
            or (candidates.office = 'S' and linkages.fec_election_year = {{ var('cycle') }})
        )
),

owners as (
    select
        linkages.committee_id,
        coalesce(
            max(case when linkages.candidate_id = committees.candidate_id then linkages.candidate_id end),
            min(linkages.candidate_id)
        ) as owner_candidate_id,
        count(distinct linkages.candidate_id) as linked_candidate_count
    from linkages
    left join {{ ref('stg_fec__committees') }} as committees
        on committees.committee_id = linkages.committee_id and {{ current_cycle('committees') }}
    group by linkages.committee_id
)

select
    linkages.candidate_id,
    linkages.office,
    linkages.committee_id,
    linkages.designation,
    owners.owner_candidate_id,
    owners.linked_candidate_count
from linkages
inner join owners using (committee_id)
