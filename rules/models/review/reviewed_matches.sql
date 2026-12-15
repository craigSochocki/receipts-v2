-- The matches Craig approved in the blind review queue, each with his reason. Only these reach
-- a screen file; a rejected or undecided proposal never does.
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
    nullif(trim(decision_reason), '') as reason,
    decided_on
from {{ ref('review_current_decisions') }}
where decision = 'approved'
