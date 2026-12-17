{#- Every committee that gave to a member in any race on record, under any of the member's FEC candidate IDs, for
    the all-cycles side of the profile's money switch (Craig, Dec 16, 2026: "Switch plus race bars"). Checks and
    in-kind gifts as the giving committee filed them (24K, 24Z), memos left out, and gifts donors earmarked through the
    committee as the member's committee filed them (15E; Craig, Dec 16, 2026: "Count earmarks"), except those ActBlue
    and WinRed passed on, which only process donors' payments. Net of refunds the way the clean rule counts them: per cycle, the larger of what the donor filed back and what the member's
    committee filed as refunded, never both. Each gift keeps its FEC row and image. -#}
{{ config(materialized='table') }}
{%- set current_cycle = var('cycle') -%}
with {{ money_windows(current_cycle) }},

{{ committee_candidates() }},

member_ids as (
    select distinct candidate_id, fec_id
    from windows
    where mark_kind = 'career'
        and congress = (select max(congress) from windows as newest where newest.candidate_id = windows.candidate_id)
),

earmark_platforms as (
    select committee_id from {{ ref('named_committees') }} where key in ('actblue', 'winred')
),

gifts as (
    -- A committee's own filing of an earmark it passed on is left out, so no gift counts twice.
    select 'pas2' as source_file, source_id, candidate_id as fec_id, cycle, committee_id as donor_committee_id,
        amount_cents, contribution_date, image_number, false as earmarked
    from {{ ref('stg_fec__committee_contributions') }}
    where transaction_type in ('24K', '24Z')
        and not is_memo
        and coalesce(memo_text, '') not ilike '%earmark%'
    union all
    select 'indiv', earmarks.source_id, committee_candidates.candidate_id, earmarks.cycle, earmarks.other_id,
        earmarks.amount_cents, earmarks.contribution_date, earmarks.image_number, true
    from {{ ref('stg_fec__individual_contributions') }} as earmarks
    join committee_candidates using (committee_id, cycle)
    where earmarks.transaction_type = '15E'
        and earmarks.other_id is not null
        and earmarks.other_id not in (select committee_id from earmark_platforms)
),

refunds_sent as (
    select 'oth' as source_file, refunds.source_id, committee_candidates.candidate_id as fec_id, refunds.cycle,
        refunds.refunded_committee_id as donor_committee_id, refunds.amount_cents
    from {{ ref('stg_fec__committee_refunds') }} as refunds
    join committee_candidates using (committee_id, cycle)
    where refunds.refunded_committee_id is not null
),

member_gifts as (
    -- A committee tied to two of a member's FEC IDs would bring its rows twice; each filed row counts once.
    select member_ids.candidate_id, gifts.*
    from member_ids
    join gifts on gifts.fec_id = member_ids.fec_id
    qualify row_number() over (partition by member_ids.candidate_id, gifts.source_file, gifts.source_id) = 1
),

member_refunds as (
    select member_ids.candidate_id, refunds_sent.*
    from member_ids
    join refunds_sent on refunds_sent.fec_id = member_ids.fec_id
    qualify row_number() over (partition by member_ids.candidate_id, refunds_sent.source_id) = 1
),

per_cycle as (
    select
        candidate_id, donor_committee_id, cycle,
        sum(greatest(amount_cents, 0)) as gift_cents,
        sum(greatest(-amount_cents, 0)) as returned_by_donor_cents
    from member_gifts
    group by all
),

refunded as (
    select candidate_id, donor_committee_id, cycle, sum(amount_cents) as refunded_by_member_cents
    from member_refunds
    group by all
),

netted as (
    select
        coalesce(per_cycle.candidate_id, refunded.candidate_id) as candidate_id,
        coalesce(per_cycle.donor_committee_id, refunded.donor_committee_id) as committee_id,
        coalesce(per_cycle.cycle, refunded.cycle) as cycle,
        coalesce(per_cycle.gift_cents, 0)
            - greatest(coalesce(per_cycle.returned_by_donor_cents, 0), coalesce(refunded.refunded_by_member_cents, 0), 0)
            as net_cents
    from per_cycle
    full join refunded using (candidate_id, donor_committee_id, cycle)
),

names as (
    select committee_id, name
    from {{ ref('stg_fec__committees') }}
    qualify row_number() over (partition by committee_id order by cycle desc) = 1
),

filed as (
    select
        candidate_id,
        donor_committee_id as committee_id,
        count(*) filter (where amount_cents > 0) as gift_count,
        list({
            'source_id': source_id, 'cycle': cast(cycle as bigint), 'contribution_date': contribution_date,
            'amount_cents': amount_cents, 'image_number': image_number, 'earmarked': earmarked
        } order by contribution_date desc nulls last, source_id) as gifts
    from member_gifts
    group by all
)

select
    netted.candidate_id,
    netted.committee_id,
    coalesce(names.name, 'Name not filed') as name,
    cast(sum(netted.net_cents) as bigint) as amount_cents,
    cast(min(netted.cycle) as bigint) as first_cycle,
    cast(max(netted.cycle) as bigint) as last_cycle,
    coalesce(any_value(filed.gift_count), 0) as gift_count,
    coalesce(any_value(filed.gifts), []) as gifts
from netted
left join names using (committee_id)
left join filed using (candidate_id, committee_id)
group by netted.candidate_id, netted.committee_id, names.name
having sum(netted.net_cents) > 0
