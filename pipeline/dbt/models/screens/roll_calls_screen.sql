-- roll-calls.json: the roll calls the swipe rule counts in the sitting Congress and the one before it (votes plan
-- choice 4), newest first, shaped like model.screens.RollCallsScreen. Each member's file lists only roll keys and
-- positions, so these facts are stored once, here.
with newest as (
    select max(congress) as congress from {{ ref('roll_calls') }}
),

counted as (
    select roll_calls.*, amendments.purpose as amendment_purpose
    from {{ ref('roll_calls') }} as roll_calls
    inner join newest on roll_calls.congress >= newest.congress - 1
    left join {{ ref('amendments') }} as amendments using (amendment_key)
    where roll_calls.swipe_kind is not null
),

-- Each party's split on each counted roll call, as the vote files print the members' parties (D, R, I), so a vote
-- row can show how the member's own party voted (member profile E19, Dec 17, 2026).
party_tallies as (
    select
        chamber, congress, session, roll_number, party,
        count(*) filter (where position in ('Yea', 'Aye', 'Guilty')) as yea,
        count(*) filter (where position in ('Nay', 'No', 'Not Guilty')) as nay,
        count(*) filter (where position like 'Present%') as present,
        count(*) filter (where position = 'Not Voting') as not_voting
    from {{ ref('int_vote_positions') }}
    group by all
),

by_roll_call as (
    select
        chamber, congress, session, roll_number,
        list({'party': party, 'yea': yea, 'nay': nay, 'present': present, 'not_voting': not_voting}
            order by party) as by_party
    from party_tallies
    group by all
)

select
    'roll-calls.json' as path,
    to_json({
        'schema': 'roll-calls/1',
        'filed_thru': max(vote_date),
        'roll_calls': coalesce(list({
            'roll': congress || '-' || session || '-' || chamber || '-' || roll_number,
            'congress': congress,
            'session': session,
            'chamber': chamber,
            'roll_number': roll_number,
            'vote_date': vote_date,
            'question': question,
            'result': result,
            'swipe_kind': swipe_kind,
            'bill_key': bill_key,
            'document': document,
            'title': title,
            'amendment_purpose': amendment_purpose,
            'yea': yea,
            'nay': nay,
            'present': present,
            'not_voting': not_voting,
            'source_url': source_url,
            'by_party': coalesce(by_party, [])
        } order by vote_date desc, chamber, session desc, roll_number desc), [])
    }) as body
from counted
left join by_roll_call using (chamber, congress, session, roll_number)
