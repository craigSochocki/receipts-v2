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
            'source_url': source_url
        } order by vote_date desc, chamber, session desc, roll_number desc), [])
    }) as body
from counted
