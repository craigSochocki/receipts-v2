-- Each House roll call that passes a bill in the House itself (step 5 choice 3): final passage, by an
-- ordinary vote or by suspending the rules. Amendments, motions and votes on another chamber's changes are left out.
select
    congress,
    session,
    roll_number,
    vote_date,
    question,
    {{ bill_key('congress', 'legis_num') }} as bill_key
from {{ ref('stg_house__roll_calls') }}
where (
        question = 'On Passage'
        or question = 'On Agreeing to the Resolution'
        or question like 'On Motion to Suspend the Rules and Pass%'
        or question like 'On Motion to Suspend the Rules and Agree%'
    )
    and question not like '%Senate Amendment%'
    and {{ bill_key('congress', 'legis_num') }} is not null
