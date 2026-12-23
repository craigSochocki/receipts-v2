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
--
-- roll_call_kind (Craig, Dec 21, 2026; bills remodel step 3, PR 1) names every roll call precisely enough for the
-- verdict's procedural tier table (VERDICT.md, READ_THE_FLOOR.md): it is the swipe_kind when the swipe rule counts
-- the vote, else one of the procedural kinds the tiers score — cloture_passage (0.5), table_bill (0.5),
-- table_amendment (0.35), recommit (0.35), rule (0.25), previous_question (0.25), cloture_proceed (0.15) — else
-- other (quorum calls, adjournment, nominations, a Speaker election, and anything the tiers leave as evidence
-- only). The tiers themselves live in the verdict build, not here; this model only names the kind.
-- Two wordings are told apart by what the file says the vote was on, never by a guess: a Senate cloture vote is
-- cloture_proceed when its question or its title says the motion to proceed and cloture_passage when it names the bill itself
-- or the motion to concur in the House's amendments, a final vote (cloture on an amendment or a nomination is
-- in no tier and stays other); a Senate tabling vote is
-- table_amendment when its title says an amendment and table_bill when its title names the bill itself. The Senate
-- writes an amendment both ways, "Amendment No. 2360" and, far more often, "Amdt. No. 2360". Cloture on a motion to
-- suspend the rules, or on an amendment to the motion to concur, is not on the bill and stays other; so does tabling
-- another motion that only mentions an amendment.
-- A House rule vote is the "On Agreeing to the Resolution" whose vote-desc begins "Providing for consideration";
-- the same question on any other resolution stays other, as does a House motion to table, whose vote-desc names
-- appeals and motions to reconsider as often as bills or amendments. The Senate's motion to commit, with or
-- without instructions, is not the House's motion to recommit and stays other.
with both_chambers as (
    select
        chamber, congress, session, roll_number, vote_date, question, cast(null as varchar) as title,
        description,
        legis_num as printed,
        case
            when question ilike '%Objections of the President%' then 'veto_override'
            when question ilike '%Agree%Conference Report%' then 'conference_report'
            when question ilike '%Concur%' and question ilike '%Senate A%' then 'concur'
            when question = 'On Passage' or question ilike 'On Motion to Suspend the Rules and Pass%' then 'passage'
            when question ilike 'On Agreeing to the %Amendment%' then 'amendment'
        end as kind,
        case
            when question ilike 'On Ordering the Previous Question%' then 'previous_question'
            when question ilike 'On Motion to Recommit%' then 'recommit'
            when question ilike 'On Agreeing to the Resolution%'
                and description ilike 'Providing for consideration of%' then 'rule'
        end as proc_kind
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, session, roll_number, vote_date, question, title,
        cast(null as varchar) as description,
        coalesce(document_name, amendment_to_document_number),
        case
            when question = 'On Overriding the Veto' then 'veto_override'
            when question = 'On the Conference Report' then 'conference_report'
            when question = 'On the Motion'
                and (title ilike 'Motion to Concur%' or title ilike 'Senate Concurs%') then 'concur'
            when question in ('On Passage of the Bill', 'On the Joint Resolution')
                and coalesce(title, '') not ilike 'En Bloc%' then 'passage'
            when question = 'On the Amendment' then 'amendment'
        end,
        case
            when question ilike 'On Cloture on the Motion to Proceed%' then 'cloture_proceed'
            when question = 'On the Cloture Motion' and title ilike '%Motion to Proceed%' then 'cloture_proceed'
            when question = 'On the Cloture Motion' and (
                title ilike '%Motion to Suspend%'
                or regexp_matches(title, '(Amdt|Amendment).* to the Motion to Concur', 'i')
            ) then 'other'
            when question = 'On the Cloture Motion' and title ilike '%Motion to Concur%' then 'cloture_passage'
            when question = 'On the Cloture Motion'
                and not regexp_matches(coalesce(title, ''), 'Amdt|Amendment|Nomination', 'i') then 'cloture_passage'
            when question = 'On the Motion to Table'
                and regexp_matches(title, 'Motion to Table.* ?(Amdt|Amendment)\.? ?(No\.?)? ?[0-9]', 'i')
                and not regexp_matches(title, 'Motion to Table.*(Motion|Point of Order|Appeal)', 'i')
                then 'table_amendment'
            when question = 'On the Motion to Table'
                and regexp_matches(title, 'Motion to Table (the )?(H\.R\.|S\.|H\.J\.Res\.|S\.J\.Res\.) [0-9]')
                then 'table_bill'
            when question = 'On the Motion' and title ilike 'Motion to Recommit%' then 'recommit'
        end
    from {{ ref('stg_senate__roll_calls') }}
),

keyed as (
    select
        *,
        {{ bill_key('congress', 'printed') }} as bill_key,
        regexp_extract({{ bill_key('congress', 'printed') }}, '^[0-9]+-([a-z]+)-', 1) as bill_type
    from both_chambers
),

swiped as (
    select
        *,
        case
            when bill_type in ('hr', 's', 'hjres', 'sjres') then kind
            when kind = 'amendment' and bill_key is null then kind
        end as swipe_kind
    from keyed
)

select
    chamber, congress, session, roll_number, vote_date, question, bill_key, swipe_kind,
    case
        when swipe_kind is not null then swipe_kind
        -- Cloture on a measure that is not a bill or joint resolution (a nomination carries no bill_key at
        -- all) is in no tier; the bill gate that swipe_kind applies to passage applies here too.
        when proc_kind = 'cloture_passage' and bill_type not in ('hr', 's', 'hjres', 'sjres') then 'other'
        when proc_kind is not null then proc_kind
        else 'other'
    end as roll_call_kind
from swiped
