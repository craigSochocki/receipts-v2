-- Each bill a roll call names, built from the vote files themselves (BILLS_MODEL.md, step 2), so every
-- roll_calls.bill_key resolves in every Congress on file. The title is the one printed on the bill's newest
-- final roll call (an amendment vote's title names the amendment, not the bill), else on its newest roll
-- call. The GovInfo record is bill_details.
with newest_first as (
    select
        kinds.bill_key,
        kinds.congress,
        roll_calls.title,
        row_number() over (
            partition by kinds.bill_key
            order by
                (kinds.swipe_kind = 'amendment'),
                (roll_calls.title is null),
                roll_calls.vote_date desc,
                roll_calls.session desc,
                roll_calls.roll_number desc
        ) as position
    from {{ ref('roll_call_kinds') }} as kinds
    inner join {{ ref('roll_calls') }} as roll_calls using (chamber, congress, session, roll_number)
    where kinds.bill_key is not null
)

select
    bill_key,
    cast(congress as bigint) as congress,
    regexp_extract(bill_key, '^[0-9]+-([a-z]+)-', 1) as bill_type,
    cast(regexp_extract(bill_key, '-([0-9]+)$', 1) as bigint) as bill_number,
    title as title_as_printed
from newest_first
where position = 1
