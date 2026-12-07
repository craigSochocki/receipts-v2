-- The same rule as Committee.is_corporate_pac in pipeline/fec/committee.py, from the same seed.
select
    committees.committee_id as donor_committee_id,
    'corporate_pac' as bloc,
    'PAC sponsored by a corporation' as rule
from {{ ref('stg_fec__committees') }} as committees
where committees.cycle = {{ var('cycle') }}
    and committees.committee_type in (
        select code from {{ ref('corporate_pac_codes') }} where field = 'committee_type'
    )
    and committees.organization_type in (
        select code from {{ ref('corporate_pac_codes') }} where field = 'organization_type'
    )
