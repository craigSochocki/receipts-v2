-- Each amendment a counted roll call voted on, keyed like a bill (BILLS_MODEL.md, step 1). The Senate files an
-- amendment as "S.Amdt. 2360" and the House as a bare amendment-num; the key is the congress, the chamber and
-- the number's digits. An amendment voted on more than once is one row; its bill, author and purpose are the
-- files' own, and agree across its votes.
with senate as (
    select
        roll_calls.congress, 'S' as chamber,
        regexp_extract(roll_calls.amendment_number, '([0-9]+)$', 1) as amendment_number,
        cast(null as varchar) as author, roll_calls.amendment_purpose as purpose, kinds.bill_key
    from {{ ref('stg_senate__roll_calls') }} as roll_calls
    inner join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
    where kinds.swipe_kind = 'amendment' and roll_calls.amendment_number is not null
),

house as (
    select
        roll_calls.congress, 'H' as chamber, roll_calls.amendment_number,
        roll_calls.amendment_author as author, cast(null as varchar) as purpose, kinds.bill_key
    from {{ ref('stg_house__roll_calls') }} as roll_calls
    inner join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
    where kinds.swipe_kind = 'amendment' and roll_calls.amendment_number is not null
),

amendments as (
    select * from senate
    union all
    select * from house
)

select
    congress::varchar || '-' || lower(chamber) || '-' || amendment_number as amendment_key,
    cast(congress as bigint) as congress,
    chamber,
    amendment_number,
    max(bill_key) as bill_key,
    max(author) as author,
    max(purpose) as purpose
from amendments
group by congress, chamber, amendment_number
