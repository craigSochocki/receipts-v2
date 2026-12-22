-- upcoming.json: the bills on the House's posted floor schedule for this week and later, shaped like
-- model.screens.UpcomingScreen. An item pulled from its week is left out, and so is a bill the House has already
-- decided that week, by roll call or by voice. An item that names no single bill keeps its row with no bill details. The Senate
-- posts no schedule file, so these are House items only.
with schedule as (
    select * from {{ ref('stg_house__floor_schedule') }}
),

-- A voice vote leaves no roll call, only the bill's latest action: the House's closing motion to reconsider, or what
-- can only follow it.
decided as (
    select distinct schedule.week_date, schedule.item_id
    from schedule
    inner join {{ ref('roll_calls') }} as roll_calls
        on roll_calls.bill_key = schedule.bill_key
        and roll_calls.chamber = 'H'
        and roll_calls.vote_date >= schedule.week_date
    where roll_calls.swipe_kind in ('passage', 'concur', 'conference_report', 'veto_override')
    union
    select schedule.week_date, schedule.item_id
    from schedule
    inner join {{ ref('bill_details') }} as details using (bill_key)
    where details.latest_action_on >= schedule.week_date
        and regexp_matches(
            details.latest_action,
            '^(Motion to reconsider laid on the table|Received in the Senate|Message on House action|Presented to President|Became Public Law)'
        )
),

ahead as (
    select schedule.*
    from schedule
    left join decided using (week_date, item_id)
    where schedule.week_date >= date_trunc('week', {{ as_of() }})
        and schedule.removed_at is null
        and decided.item_id is null
    qualify row_number() over (
        partition by schedule.week_date, schedule.legis_num order by schedule.added_at desc, schedule.item_id desc
    ) = 1
),

-- The sponsor as they were serving the day the bill was introduced.
sponsors as (
    select details.bill_key, terms.full_name, terms.party, terms.state
    from {{ ref('bill_details') }} as details
    inner join {{ ref('stg_legislators__terms') }} as terms
        on terms.bioguide_id = details.sponsor_bioguide_id
        and details.introduced_on between terms.term_start and terms.term_end
    qualify row_number() over (partition by details.bill_key order by terms.term_start desc) = 1
),

items as (
    select
        ahead.week_date,
        ahead.category,
        ahead.item_id,
        ahead.legis_num,
        ahead.bill_key,
        ahead.floor_text,
        ahead.source_url,
        details.title,
        details.short_title,
        details.summary_first_sentence,
        sponsors.full_name as sponsor_name,
        sponsors.party as sponsor_party,
        sponsors.state as sponsor_state,
        details.cosponsor_count,
        details.latest_action,
        details.latest_action_on,
        details.congressgov_url
    from ahead
    left join {{ ref('bill_details') }} as details using (bill_key)
    left join sponsors using (bill_key)
)

select
    'upcoming.json' as path,
    to_json({
        'schema': 'upcoming/1',
        'filed_thru': (select max(week_date) from schedule),
        'items': coalesce((
            select list({
                'week_date': week_date, 'category': category, 'legis_num': legis_num, 'bill_key': bill_key,
                'floor_text': floor_text, 'source_url': source_url, 'title': title, 'short_title': short_title,
                'summary_first_sentence': summary_first_sentence, 'sponsor_name': sponsor_name,
                'sponsor_party': sponsor_party, 'sponsor_state': sponsor_state, 'cosponsor_count': cosponsor_count,
                'latest_action': latest_action, 'latest_action_on': latest_action_on,
                'congressgov_url': congressgov_url
            } order by
                week_date,
                case category when 'rule' then 1 when 'suspension' then 2 else 3 end,
                item_id
            ) from items
        ), [])
    }) as body
