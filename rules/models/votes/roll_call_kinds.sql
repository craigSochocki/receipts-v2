-- Which roll calls the swipe rule can count (votes plan, choice 2, Craig Dec 7): final passage of a bill or joint
-- resolution (also under suspension), adopting a conference report, agreeing to the other chamber's amendment, a veto
-- override, and agreeing to an amendment. One row per roll call; swipe_kind is null for everything else (cloture,
-- motions, nominations, simple and concurrent resolutions, rules).
-- The wordings are the ones the Clerk and the Senate print, read from the 115th to 119th Congress's files
-- (docs: HANDOFF.md). The House varies one question many ways (concurring alone has about 15), so it is matched by
-- pattern; the Senate prints generic questions, so "On the Motion" is told apart by the start of its vote title.
-- A Senate amendment vote keys to the document the amendment amends, which the file names in
-- amendment_to_document_number; a second-degree amendment, whose target is another amendment, and any
-- amendment vote whose bill the file does not name keep a null bill_key and stay in.
with both_chambers as (
    select
        chamber, congress, session, roll_number, vote_date, question, cast(null as varchar) as title,
        legis_num as printed,
        case
            when question ilike '%Objections of the President%' then 'veto_override'
            when question ilike '%Agree%Conference Report%' then 'conference_report'
            when question ilike '%Concur%' and question ilike '%Senate A%' then 'concur'
            when question = 'On Passage' or question ilike 'On Motion to Suspend the Rules and Pass%' then 'passage'
            when question ilike 'On Agreeing to the %Amendment%' then 'amendment'
        end as kind
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, session, roll_number, vote_date, question, title,
        coalesce(document_name, amendment_to_document_number),
        case
            when question = 'On Overriding the Veto' then 'veto_override'
            when question = 'On the Conference Report' then 'conference_report'
            when question = 'On the Motion'
                and (title ilike 'Motion to Concur%' or title ilike 'Senate Concurs%') then 'concur'
            when question in ('On Passage of the Bill', 'On the Joint Resolution')
                and coalesce(title, '') not ilike 'En Bloc%' then 'passage'
            when question = 'On the Amendment' then 'amendment'
        end
    from {{ ref('stg_senate__roll_calls') }}
),

keyed as (
    select
        *,
        {{ bill_key('congress', 'printed') }} as bill_key,
        regexp_extract({{ bill_key('congress', 'printed') }}, '^[0-9]+-([a-z]+)-', 1) as bill_type
    from both_chambers
)

select
    chamber, congress, session, roll_number, vote_date, question, bill_key,
    case
        when bill_type in ('hr', 's', 'hjres', 'sjres') then kind
        when kind = 'amendment' and bill_key is null then kind
    end as swipe_kind
from keyed
