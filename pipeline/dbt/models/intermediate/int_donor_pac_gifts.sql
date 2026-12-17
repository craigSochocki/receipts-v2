{#- What each donor gave each PAC this cycle, itemized gifts only: the PAC's own filings of individuals' gifts, and
    gifts a donor earmarked to a PAC through someone else, credited to that PAC. Rows ActBlue, WinRed and conduits
    file are left out, since the PAC files the same gift. Party and candidate committees aren't PACs. -#}
{{ config(materialized='table') }}

with pacs as (
    select committees.committee_id from {{ ref('stg_fec__committees') }} as committees
    where {{ current_cycle('committees') }}
        and committees.committee_type in ('N', 'Q', 'O', 'V', 'W')
        and committees.committee_id not in (select committee_id from {{ ref('named_committees') }} where key in ('actblue', 'winred'))
        and committees.committee_id not in {{ receipts_rules.conduit_committee_ids() }}
),

passers as (
    select committee_id from {{ ref('named_committees') }} where key in ('actblue', 'winred')
    union all
    select * from {{ receipts_rules.conduit_committee_ids() }}
),

gifts as (
    select
        {{ donor_key('gifts.contributor_name', 'gifts.zip_code') }} as donor_key,
        case when gifts.transaction_type = '15E' and gifts.other_id in (select committee_id from pacs)
            then gifts.other_id else gifts.committee_id end as pac_id,
        gifts.amount_cents
    from {{ ref('stg_fec__individual_contributions') }} as gifts
    where {{ current_cycle('gifts') }}
        and not gifts.is_memo
        and gifts.entity_type = 'IND'
        and gifts.committee_id not in (select committee_id from passers)
)

select donor_key, pac_id, sum(amount_cents) as amount_cents
from gifts
where donor_key is not null and pac_id in (select committee_id from pacs)
group by donor_key, pac_id
