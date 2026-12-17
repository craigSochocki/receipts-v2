{#- Outside spending per member (member profile E19, Dec 17, 2026): what independent groups spent, which the member
    never received. for_cents = spent for the member or against their strongest opponent, as the Clean rule credits
    it; against_cents = spent against the member or for that opponent. The opponent credit uses this cycle's general
    election results only (strongest_opponents). One row per member, Congress and window: current is the window the
    Clean mark reads, career every cycle loaded. Rows with no candidate stay out, as in outside_spending. -#}
{{ config(materialized='table') }}
{%- set current_cycle = var('cycle') -%}
with {{ money_windows(current_cycle) }},

{{ strongest_opponents() }},

spending as (
    select candidate_id, cycle, stance, coalesce(election, 'other') as election, amount_cents
    from {{ ref('outside_spending') }}
),

-- Spending against a candidate counts for the rival the Clean rule credits it to.
opponent_spending as (
    select opponents.credited_id as fec_id, spending.cycle, 'for' as side, spending.amount_cents
    from spending
    join strongest_opponents as opponents on opponents.target_id = spending.candidate_id
    where spending.stance = 'oppose'
        and opponents.credited_id is not null
        and spending.cycle = {{ current_cycle }}
        and spending.election in ('general', 'other')
),

-- strongest_opponents pairs each candidate with their top rival; spending for that rival reads against the member.
rival_spending as (
    select opponents.target_id as fec_id, spending.cycle, 'against' as side, spending.amount_cents
    from spending
    join strongest_opponents as opponents on opponents.credited_id = spending.candidate_id
    where spending.stance = 'support'
        and spending.cycle = {{ current_cycle }}
        and spending.election in ('general', 'other')
),

sided as (
    select candidate_id as fec_id, cycle, case stance when 'support' then 'for' else 'against' end as side, amount_cents
    from spending
    union all
    select fec_id, cycle, side, amount_cents from opponent_spending
    union all
    select fec_id, cycle, side, amount_cents from rival_spending
)

select
    cast(windows.congress as bigint) as congress,
    windows.candidate_id,
    windows.mark_kind,
    cast(coalesce(sum(sided.amount_cents) filter (where sided.side = 'for'), 0) as bigint) as for_cents,
    cast(coalesce(sum(sided.amount_cents) filter (where sided.side = 'against'), 0) as bigint) as against_cents
from windows
left join sided on sided.fec_id = windows.fec_id and sided.cycle >= windows.first_cycle
group by all
