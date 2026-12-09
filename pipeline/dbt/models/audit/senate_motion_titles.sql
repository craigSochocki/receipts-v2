-- The Senate prints "On the Motion" for many different motions, and says which in vote_title. Read here, with
-- numbers blanked, for the generic questions the swipe rule has to tell apart (votes plan, choice 2).
-- Amendment titles are always "<senator> Amdt. No. N", so they collapse to one row; its no_document count is how
-- many amendment votes name no bill, which the amendment keys (Task 6) need.
select
    question,
    case
        when question = 'On the Amendment' then '(amendment named by its sponsor)'
        else regexp_replace(title, '[0-9]+', 'N', 'g')
    end as title_pattern,
    count(*) as roll_calls,
    count(*) filter (where document_name is null) as no_document,
    arg_max(document_name, vote_date) filter (where document_name is not null) as example_document
from {{ ref('stg_senate__roll_calls') }}
where question in ('On the Motion', 'On the Amendment', 'On the Joint Resolution')
group by question, title_pattern
order by question, roll_calls desc
limit 150
