-- The facts rules/rrl/votes.rrl reads: each member's position on each procedural roll call and bill, as named states.
--   side: for or against the bill, by what a yes meant; none when they cast no yes or no, or when the vote took no
--     side on the bill.
--   carried: yes or no, whether the motion passed.
--   final_vote_after: yes when the member later voted yes or no on the bill itself (passage, concurring, a conference
--     report or a veto override).
--   last_gate: no when the member later took a side on the bill in another procedural vote. A motion to table the
--     bill that failed decided nothing, so it never replaces an earlier gate, and neither does a leader_no.
--   leader_no: yes when the Senate majority leader voted no on a cloture motion that failed. Leaders often do this on
--     a bill they support, because only the winning side can ask for the vote again (Craig, Dec 22, 2026).
-- "Later" is a later date, session and roll number; a member's votes are all in their own chamber at the time.
with sides as (
    select
        gates.*,
        votes.bioguide_id,
        case
            when votes.position not in ('yes', 'no') or votes.position is null or gates.yes_is is null then 'none'
            when votes.position = 'yes' then gates.yes_is
            when gates.yes_is = 'for' then 'against'
            else 'for'
        end as side,
        gates.roll_call_kind in ('cloture_passage', 'cloture_proceed') and not gates.carried
            and votes.position = 'no' and exists (
                select 1 from {{ ref('stg_legislators__senate_majority_leaders') }} as leaders
                where leaders.bioguide_id = votes.bioguide_id
                    and gates.chamber = 'S'
                    and gates.vote_date >= leaders.started_on
                    and gates.vote_date < coalesce(leaders.ended_on, date '9999-12-31')
            ) as leader_no,
        (gates.vote_date, gates.session, gates.roll_number) as cast_at
    from {{ ref('procedural_votes') }} as gates
    inner join {{ ref('votes') }} as votes using (chamber, congress, session, roll_number)
),

final_votes as (
    select
        kinds.chamber, kinds.bill_key, votes.bioguide_id,
        max((kinds.vote_date, kinds.session, kinds.roll_number)) as last_at
    from {{ ref('roll_call_kinds') }} as kinds
    inner join {{ ref('votes') }} as votes using (chamber, congress, session, roll_number)
    where kinds.swipe_kind in ('passage', 'concur', 'conference_report', 'veto_override')
        and votes.position in ('yes', 'no')
    group by kinds.chamber, kinds.bill_key, votes.bioguide_id
),

last_gates as (
    select chamber, bill_key, bioguide_id, max(cast_at) as last_at
    from sides
    where side <> 'none' and not (roll_call_kind = 'table_bill' and not carried) and not leader_no
    group by chamber, bill_key, bioguide_id
)

select
    sides.chamber, sides.congress, sides.session, sides.roll_number, sides.bill_key, sides.bioguide_id,
    sides.roll_call_kind,
    sides.side,
    case when sides.carried then 'yes' else 'no' end as carried,
    case when final_votes.last_at > sides.cast_at then 'yes' else 'no' end as final_vote_after,
    case when last_gates.last_at > sides.cast_at then 'no' else 'yes' end as last_gate,
    case when sides.leader_no then 'yes' else 'no' end as leader_no
from sides
left join final_votes using (chamber, bill_key, bioguide_id)
left join last_gates using (chamber, bill_key, bioguide_id)
