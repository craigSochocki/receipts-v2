-- Every proposal waiting for a call (route 'queued' in review_routing), as the reviewer sees it: who spoke is hidden (macro redact),
-- and so is the source link whenever a person had to be hidden, since a campaign site's address
-- names its candidate.
select
    item_id,
    item_kind,
    source_name,
    cast(said_on as date) as said_on,
    case when coalesce(trim(redact), '') = '' then source_url end as source_url,
    {{ redact('exact_text', 'redact') }} as exact_text,
    bill_key,
    bill_title,
    bill_summary,
    nullif(proposed_side, '') as proposed_side,
    match_type,
    {{ redact('reasoning', 'redact') }} as reasoning,
    cast(proposed_on as date) as proposed_on
from {{ ref('review_routing') }}
where route = 'queued'
