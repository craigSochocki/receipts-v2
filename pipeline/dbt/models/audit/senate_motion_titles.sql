-- The Senate prints "On the Motion" for many different motions, and says which in vote_title. Read here, with
-- numbers blanked, for the three generic questions the swipe rule has to tell apart (votes plan, choice 2).
select
    question,
    regexp_replace(title, '[0-9]+', 'N', 'g') as title_pattern,
    count(*) as roll_calls,
    arg_max(document_name, vote_date) as example_document
from {{ ref('stg_senate__roll_calls') }}
where question in ('On the Motion', 'On the Amendment', 'On the Joint Resolution')
group by question, title_pattern
order by question, roll_calls desc
limit 150
