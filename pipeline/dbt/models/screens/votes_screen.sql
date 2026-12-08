-- votes.json, shaped like model.screens.VotesScreen: the hidden preview of the votes step's first slice,
-- each chamber's newest roll calls with each party's split. Totals are the file's own.
with positions as (
    select chamber, congress, session, roll_number, party, position from {{ ref('stg_house__positions') }}
    union all
    select chamber, congress, session, roll_number, party, position from {{ ref('stg_senate__positions') }}
),

party_tallies as (
    select
        chamber,
        congress,
        session,
        roll_number,
        party,
        count(*) filter (where position in ('Yea', 'Aye', 'Guilty')) as yea,
        count(*) filter (where position in ('Nay', 'No', 'Not Guilty')) as nay,
        count(*) filter (where position like 'Present%') as present,
        count(*) filter (where position = 'Not Voting') as not_voting
    from positions
    group by chamber, congress, session, roll_number, party
),

by_roll_call as (
    select
        chamber,
        congress,
        session,
        roll_number,
        list({'party': party, 'yea': yea, 'nay': nay, 'present': present, 'not_voting': not_voting}
            order by party) as by_party
    from party_tallies
    group by chamber, congress, session, roll_number
),

-- The Senate's document name and vote title stand where the Clerk prints legis-num and vote-desc.
both_chambers as (
    select
        chamber, congress, session, roll_number, vote_date, question, result, legis_num, description,
        yea_total, nay_total, present_total, not_voting_total, source_url
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, session, roll_number, vote_date, question, result, document_name, title,
        yea_total, nay_total, present_total, not_voting_total, source_url
    from {{ ref('stg_senate__roll_calls') }}
),

-- The preview keeps each chamber's 25 newest roll calls; every one is saved for the vote record to come.
newest as (
    select * from both_chambers
    qualify row_number() over (
        partition by chamber order by vote_date desc, congress desc, session desc, roll_number desc
    ) <= 25
),

roll_calls as (
    select list({
        'congress': roll_calls.congress,
        'session': roll_calls.session,
        'chamber': roll_calls.chamber,
        'roll_number': roll_calls.roll_number,
        'vote_date': roll_calls.vote_date,
        'question': roll_calls.question,
        'result': roll_calls.result,
        'legis_num': roll_calls.legis_num,
        'description': roll_calls.description,
        'yea': roll_calls.yea_total,
        'nay': roll_calls.nay_total,
        'present': roll_calls.present_total,
        'not_voting': roll_calls.not_voting_total,
        'by_party': coalesce(by_roll_call.by_party, []),
        'source_url': roll_calls.source_url
    } order by roll_calls.vote_date desc, roll_calls.chamber, roll_calls.congress desc, roll_calls.session desc,
        roll_calls.roll_number desc) as roll_calls,
        max(roll_calls.vote_date) as filed_thru
    from newest as roll_calls
    left join by_roll_call using (chamber, congress, session, roll_number)
)

select
    'votes.json' as path,
    to_json({
        'schema': 'votes/1',
        'filed_thru': filed_thru,
        'roll_calls': coalesce(roll_calls, [])
    }) as body
from roll_calls
