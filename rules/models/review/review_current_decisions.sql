-- Each proposal with the decision that still applies to it. A decision applies only while the
-- proposal still proposes the same bill, side and match type; a changed proposal waits again.
select
    proposals.*,
    decisions.decision,
    decisions.reason as decision_reason,
    cast(decisions.decided_on as date) as decided_on
from {{ ref('review_proposals') }} as proposals
left join {{ ref('review_decisions') }} as decisions
    on decisions.item_id = proposals.item_id
    and coalesce(decisions.proposed_bill_key, '') = coalesce(proposals.bill_key, '')
    and coalesce(decisions.proposed_side, '') = coalesce(proposals.proposed_side, '')
    and coalesce(decisions.match_type, '') = coalesce(proposals.match_type, '')
