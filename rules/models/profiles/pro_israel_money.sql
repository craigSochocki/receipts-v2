{#- Money from the PACs that call themselves pro-Israel in their own words (seed pro_israel_pacs; Craig, Dec 16,
    2026: "Self-described, each named"), per member and PAC, counted the way Craig's clean rule counts AIPAC in the
    current window: gifts kept, earmarks the PAC passed on included, net of refunds; and outside spending for the
    member or against their strongest opponent. against_cents mirrors that (Craig, Dec 17, 2026: "Show against too"):
    outside spending against the member or for their strongest opponent, and gifts that opponent kept this cycle.
    Each PAC stays its own row: J Street and AIPAC never add up. -#}
{{ config(materialized='table') }}
{%- set current_cycle = var('cycle') -%}
with {{ money_windows(current_cycle) }},

{{ committee_candidates() }},

{{ strongest_opponents() }},

listed as (
    select key, committee_id, name, source_url from {{ ref('pro_israel_pacs') }}
),

current_windows as (
    select * from windows where mark_kind = 'current'
),

gifts as (
    -- Checks and in-kind gifts as the PAC filed them, then earmarks it passed on as the member's committee filed them.
    select 'pas2' as source_file, source_id, candidate_id as fec_id, cycle, committee_id as donor_committee_id,
        amount_cents
    from {{ ref('stg_fec__committee_contributions') }}
    where transaction_type in ('24K', '24Z')
        and not is_memo
        and coalesce(memo_text, '') not ilike '%earmark%'
        and committee_id in (select committee_id from listed)
    union all
    select 'indiv', earmarks.source_id, committee_candidates.candidate_id, earmarks.cycle, earmarks.other_id,
        earmarks.amount_cents
    from {{ ref('stg_fec__individual_contributions') }} as earmarks
    join committee_candidates using (committee_id, cycle)
    where earmarks.transaction_type = '15E'
        and earmarks.other_id in (select committee_id from listed)
),

refunds_sent as (
    select 'oth' as source_file, refunds.source_id, committee_candidates.candidate_id as fec_id, refunds.cycle,
        refunds.refunded_committee_id as donor_committee_id, refunds.amount_cents
    from {{ ref('stg_fec__committee_refunds') }} as refunds
    join committee_candidates using (committee_id, cycle)
    where refunds.refunded_committee_id in (select committee_id from listed)
),

donor_money as (
    select *,
        greatest(amount_cents, 0) as gift_cents,
        greatest(-amount_cents, 0) as returned_by_donor_cents,
        0 as refunded_by_member_cents
    from gifts
    union all
    select *, 0, 0, amount_cents
    from refunds_sent
),

member_money as (
    select members_ids.congress, members_ids.candidate_id, donor_money.*
    from (select distinct congress, candidate_id, fec_id from current_windows) as members_ids
    join donor_money on donor_money.fec_id = members_ids.fec_id
    qualify row_number() over (
        partition by members_ids.congress, members_ids.candidate_id, donor_money.source_file, donor_money.source_id
    ) = 1
),

per_donor_cycle as (
    select
        congress, candidate_id, donor_committee_id, cycle,
        sum(gift_cents) as gift_cents,
        greatest(sum(returned_by_donor_cents), sum(refunded_by_member_cents), 0) as refund_cents
    from member_money
    group by all
),

kept as (
    -- The clean rule's order: a donor's refunds pay back its oldest gifts first.
    select
        windows.congress, windows.candidate_id, gifts.donor_committee_id as committee_id,
        greatest(
            coalesce(sum(gifts.gift_cents) filter (where gifts.cycle >= windows.first_cycle), 0)
            - greatest(
                coalesce(sum(gifts.refund_cents) filter (where gifts.cycle >= windows.first_cycle), 0)
                    - greatest(
                        coalesce(sum(gifts.gift_cents - gifts.refund_cents) filter (where gifts.cycle < windows.first_cycle), 0),
                        0
                    ),
                0
            ),
            0
        ) as kept_cents
    from (select distinct congress, candidate_id, first_cycle from current_windows) as windows
    join per_donor_cycle as gifts using (congress, candidate_id)
    group by all
),

help as (
    select spender_committee_id as committee_id, candidate_id as fec_id, cycle, amount_cents
    from {{ ref('outside_spending') }}
    where stance = 'support' and spender_committee_id in (select committee_id from listed)
    union all
    select spending.spender_committee_id, opponents.credited_id, spending.cycle, spending.amount_cents
    from {{ ref('outside_spending') }} as spending
    join strongest_opponents as opponents on opponents.target_id = spending.candidate_id
    where spending.stance = 'oppose'
        and spending.cycle = {{ current_cycle }}
        and coalesce(spending.election, 'other') in ('general', 'other')
        and opponents.credited_id is not null
        and spending.spender_committee_id in (select committee_id from listed)
),

helped as (
    select windows.congress, windows.candidate_id, help.committee_id, sum(help.amount_cents) as helped_cents
    from current_windows as windows
    join help on help.fec_id = windows.fec_id and help.cycle >= windows.first_cycle
    group by all
),

rivals as (
    select distinct windows.congress, windows.candidate_id, opponents.credited_id as rival_id
    from current_windows as windows
    join strongest_opponents as opponents on opponents.target_id = windows.fec_id
    where opponents.credited_id is not null
),

harm as (
    select windows.congress, windows.candidate_id, spending.spender_committee_id as committee_id, spending.amount_cents
    from current_windows as windows
    join {{ ref('outside_spending') }} as spending
        on spending.candidate_id = windows.fec_id and spending.cycle >= windows.first_cycle
    where spending.stance = 'oppose' and spending.spender_committee_id in (select committee_id from listed)
    union all
    select rivals.congress, rivals.candidate_id, spending.spender_committee_id, spending.amount_cents
    from rivals
    join {{ ref('outside_spending') }} as spending on spending.candidate_id = rivals.rival_id
    where spending.stance = 'support'
        and spending.cycle = {{ current_cycle }}
        and coalesce(spending.election, 'other') in ('general', 'other')
        and spending.spender_committee_id in (select committee_id from listed)
    union all
    -- What the opponent kept from the PAC this cycle, earmarks included, net of refunds.
    select congress, candidate_id, committee_id, greatest(gift_cents - refund_cents, 0)
    from (
        select
            rivals.congress, rivals.candidate_id, money.donor_committee_id as committee_id,
            sum(money.gift_cents) as gift_cents,
            greatest(sum(money.returned_by_donor_cents), sum(money.refunded_by_member_cents), 0) as refund_cents
        from rivals
        join donor_money as money on money.fec_id = rivals.rival_id and money.cycle = {{ current_cycle }}
        group by all
    )
),

opposed as (
    select congress, candidate_id, committee_id, sum(amount_cents) as against_cents
    from harm
    group by all
)

select
    cast(congress as bigint) as congress,
    candidate_id,
    listed.key,
    listed.committee_id,
    listed.name,
    listed.source_url,
    coalesce(kept.kept_cents, 0) as kept_cents,
    coalesce(helped.helped_cents, 0) as helped_cents,
    cast(coalesce(opposed.against_cents, 0) as bigint) as against_cents
from (
    select congress, candidate_id, committee_id from kept
    union select congress, candidate_id, committee_id from helped
    union select congress, candidate_id, committee_id from opposed
) as pairs
join listed using (committee_id)
left join kept using (congress, candidate_id, committee_id)
left join helped using (congress, candidate_id, committee_id)
left join opposed using (congress, candidate_id, committee_id)
where coalesce(kept.kept_cents, 0) > 0 or coalesce(helped.helped_cents, 0) > 0 or coalesce(opposed.against_cents, 0) > 0
