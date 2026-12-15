-- The matches that publish: those Craig approved in the blind review queue, each with his reason, and
-- the confident ones that skipped review once their night's spot check passed (review_routing). basis
-- says which, so a screen can label a skipped one "two AI reads agreed". A rejected, undecided, held or
-- queued proposal never reaches a screen.
select
    item_id,
    item_kind,
    source_name,
    cast(said_on as date) as said_on,
    exact_text,
    source_url,
    bill_key,
    proposed_side as side,
    match_type,
    case when route = 'approved' then 'reviewed' else 'two AI reads agreed' end as basis,
    nullif(trim(decision_reason), '') as reason,
    decided_on
from {{ ref('review_routing') }}
where route in ('approved', 'skipped_review')
