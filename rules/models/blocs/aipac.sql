select
    committee_id as donor_committee_id,
    'aipac' as bloc,
    'listed as AIPAC in named_committees' as rule
from {{ ref('named_committees') }}
where key = 'aipac'
