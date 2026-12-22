-- What each procedural roll call decided, one row per roll call and bill: the bill it was on, whether a yes was a vote
-- for the bill or against it, and whether the motion carried. Facts only; the weights, gates and caps are in
-- rules/rrl/votes.rrl.
--
-- A House rule, and the previous question on it, is filed under the rule's own number (H.Res. 1698), so its bills are
-- the ones its text names: "Providing for consideration of the bill (S. 4668)". A rule that names several bills has a
-- row for each. A previous question whose text names none takes them from the vote on the same rule. A bill is only
-- ever one the file names.
-- Yes on cloture, on a rule or on the previous question moves the bill along (for); yes on tabling or recommitting
-- the bill stops it (against). Tabling an amendment is a vote on the amendment and says nothing about the bill, so
-- yes_is is null there.
with rolls as (
    select chamber, congress, session, roll_number, result, legis_num as printed, description
    from {{ ref('stg_house__roll_calls') }}
    union all
    select chamber, congress, session, roll_number, result, document_name, cast(null as varchar)
    from {{ ref('stg_senate__roll_calls') }}
),

procedural as (
    select
        kinds.chamber, kinds.congress, kinds.session, kinds.roll_number, kinds.vote_date, kinds.roll_call_kind,
        kinds.bill_key, rolls.result, {{ bill_key('kinds.congress', 'rolls.printed') }} as measure_key,
        regexp_extract_all(rolls.description, '\(((H\.\s?R\.|S\.|[HS]\.\s?J\.\s?Res\.)\s?[0-9]+)\)', 1) as named
    from {{ ref('roll_call_kinds') }} as kinds
    inner join rolls using (chamber, congress, session, roll_number)
    where kinds.roll_call_kind in ('cloture_passage', 'cloture_proceed', 'table_bill', 'table_amendment',
        'recommit', 'rule', 'previous_question')
),

rule_bills as (
    select distinct congress, measure_key, unnest(named) as printed
    from procedural
    where roll_call_kind = 'rule'
),

on_rules as (
    select procedural.*, unnest(named) as printed
    from procedural
    where roll_call_kind in ('rule', 'previous_question')
    union all
    select procedural.*, rule_bills.printed
    from procedural
    inner join rule_bills using (congress, measure_key)
    where procedural.roll_call_kind = 'previous_question' and coalesce(len(procedural.named), 0) = 0
),

on_bills as (
    select chamber, congress, session, roll_number, vote_date, roll_call_kind, result, bill_key
    from procedural
    where roll_call_kind not in ('rule', 'previous_question') and bill_key is not null
    union
    select chamber, congress, session, roll_number, vote_date, roll_call_kind, result,
        {{ bill_key('congress', 'printed') }}
    from on_rules
)

select
    chamber, congress, session, roll_number, vote_date, roll_call_kind, bill_key,
    case
        when roll_call_kind in ('table_bill', 'recommit') then 'against'
        when roll_call_kind <> 'table_amendment' then 'for'
    end as yes_is,
    case
        when result ilike '%Rejected%' or result ilike '%Failed%' or result ilike '%Not Agreed%' then false
        when result ilike '%Agreed to%' or result ilike '%Passed%' then true
    end as carried
from on_bills
