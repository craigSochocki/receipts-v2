-- Each amendment a counted roll call voted on, keyed like a bill (BILLS_MODEL.md, step 1). The Senate files an
-- amendment as "S.Amdt. 2360" and the House as a bare amendment-num; the key is the congress, the chamber and
-- the number's digits. An amendment voted on more than once is one row; its bill, author and purpose are the
-- files' own, and agree across its votes.
--
-- The last three columns are the amendment's item in the parent bill's GovInfo Bill Status file: its official
-- description and purpose, and its number as GovInfo numbers it. The item joins through the recorded votes the
-- item itself claims (bill, chamber, session, roll), never through amendment numbers: the House Clerk's
-- amendment-num is a different numbering from the H.Amdt. number, so a number join would blend two numberings.
-- An amendment no item claims keeps nulls and is never given another amendment's text.
with senate as (
    select
        roll_calls.congress, 'S' as chamber, 'Senate' as chamber_name,
        roll_calls.session, roll_calls.roll_number,
        regexp_extract(roll_calls.amendment_number, '([0-9]+)$', 1) as amendment_number,
        cast(null as varchar) as author, roll_calls.amendment_purpose as purpose, kinds.bill_key
    from {{ ref('stg_senate__roll_calls') }} as roll_calls
    inner join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
    where kinds.swipe_kind = 'amendment' and roll_calls.amendment_number is not null
),

house as (
    select
        roll_calls.congress, 'H' as chamber, 'House' as chamber_name,
        roll_calls.session, roll_calls.roll_number,
        roll_calls.amendment_number,
        roll_calls.amendment_author as author, cast(null as varchar) as purpose, kinds.bill_key
    from {{ ref('stg_house__roll_calls') }} as roll_calls
    inner join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
    where kinds.swipe_kind = 'amendment' and roll_calls.amendment_number is not null
),

amendments as (
    select * from senate
    union all
    select * from house
),

matched as (
    select
        amendments.congress, amendments.chamber, amendments.amendment_number,
        max(staged.description) as description,
        max(staged.purpose) as billstatus_purpose,
        max(staged.amendment_number) as billstatus_number
    from amendments
    inner join {{ ref('stg_govinfo__bill_amendments') }} as staged
        on staged.congress::varchar || '-' || staged.bill_type || '-' || staged.bill_number::varchar
            = amendments.bill_key
        and staged.vote_chamber = amendments.chamber_name
        and staged.vote_session = amendments.session
        and staged.vote_roll_number = amendments.roll_number
    group by amendments.congress, amendments.chamber, amendments.amendment_number
)

select
    amendments.congress::varchar || '-' || lower(amendments.chamber) || '-'
        || amendments.amendment_number as amendment_key,
    cast(amendments.congress as bigint) as congress,
    amendments.chamber,
    amendments.amendment_number,
    max(amendments.bill_key) as bill_key,
    max(amendments.author) as author,
    max(amendments.purpose) as purpose,
    max(matched.description) as description,
    max(matched.billstatus_purpose) as billstatus_purpose,
    max(matched.billstatus_number) as billstatus_number
from amendments
left join matched using (congress, chamber, amendment_number)
group by amendments.congress, amendments.chamber, amendments.amendment_number
