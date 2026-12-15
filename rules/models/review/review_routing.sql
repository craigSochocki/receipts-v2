-- Where each proposal goes (Craig, Dec 15, 2026: "Check a sample first" and "Low only + spot check").
-- A promise that names no bill, which two separate AI reads both called a promise, is a confident item.
-- Every other proposal is low confidence and always waits in the queue.
-- A random share of each night's confident items goes to the queue as a spot check: 1 in 5 of the first
-- night's (Dec 14, 2026), 1 in 10 after that, and at least one a night. The pick is by the item ID's
-- hash, so it stays the same from night to night. The rest of that night's confident items are held
-- until every spot check is decided. If none of that night's confident items was rejected, the held
-- ones skip review and publish labeled "two AI reads agreed"; one rejection sends them all to the queue.
with proposals as (
    select
        *,
        match_type = 'no_bill_named' as confident
    from {{ ref('review_current_decisions') }}
),

picked as (
    select
        *,
        confident and (
            md5_number(item_id) % (case when proposed_on = '2026-12-14' then 5 else 10 end) = 0
            or row_number() over (partition by proposed_on, confident order by md5(item_id)) = 1
        ) as spot_check
    from proposals
),

nights as (
    select
        proposed_on,
        count(*) filter (where spot_check and decision is null) as checks_waiting,
        count(*) filter (where decision = 'rejected') as rejected
    from picked
    where confident
    group by proposed_on
)

select
    picked.*,
    case
        when picked.decision is not null then picked.decision
        when not picked.confident or picked.spot_check or nights.rejected > 0 then 'queued'
        when nights.checks_waiting > 0 then 'held'
        else 'skipped_review'
    end as route
from picked
left join nights on nights.proposed_on = picked.proposed_on
