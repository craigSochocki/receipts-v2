-- One file per member of the House or Senate in the seats table: member-votes/<candidate_id>.json, shaped like
-- model.screens.MemberVotesScreen. The member's position on each roll call in roll-calls.json, newest first, by
-- roll key; a member with no vote in the window gets an empty list. Joined by Bioguide ID, never by name.
-- Only the roll calls the swipe rule counts appear here (the counted-only rule lives at read time since
-- votes published whole, bills remodel step 3): roll-calls.json lists the same set.
-- For the verdict, the file also has the member's procedural votes that count (scored_procedural_votes) on the bills a
-- visitor can rate, and their funding score with the figures it was worked out from, for the newest Congress the member
-- has a seat in, the same one whose Clean mark the site shows. The Senate majority leader's no on a failed cloture vote
-- is listed too, marked leader_no at weight 0, so the site can show it without scoring it (Craig, Dec 22, 2026). So is
-- every yes or no on killing an amendment to one of those bills, at weight 0 with side none: nothing says whether the
-- amendment helped or hurt the bill, so the vote takes no side on it (Craig, Dec 23, 2026).
with newest as (
    select max(congress) as congress from {{ ref('roll_calls') }}
),

members as (
    select distinct candidate_id, bioguide_id
    from {{ ref('seats') }}
    where candidate_id is not null and bioguide_id is not null
),

lines as (
    select
        members.candidate_id,
        list({
            'roll': votes.congress || '-' || votes.session || '-' || votes.chamber || '-' || votes.roll_number,
            'position': votes.position
        } order by roll_calls.vote_date desc, votes.session desc, votes.roll_number desc) as votes,
        max(roll_calls.vote_date) as filed_thru
    from members
    inner join {{ ref('votes') }} as votes using (bioguide_id)
    inner join {{ ref('roll_calls') }} as roll_calls using (chamber, congress, session, roll_number)
    inner join newest on votes.congress >= newest.congress - 1
    where roll_calls.swipe_kind is not null
    group by members.candidate_id
),

shown_gates as (
    select chamber, congress, session, roll_number, bill_key, bioguide_id, kind, side,
        cast(weight as double) as weight, false as leader_no
    from {{ ref('scored_procedural_votes') }}
    where weight > 0
    union all
    select chamber, congress, session, roll_number, bill_key, bioguide_id, roll_call_kind, side, 0.0, true
    from {{ ref('member_procedural_votes') }}
    where leader_no = 'yes' and final_vote_after = 'no'
    union all
    select chamber, congress, session, roll_number, bill_key, bioguide_id, roll_call_kind, side, 0.0, false
    from {{ ref('member_procedural_votes') }}
    where roll_call_kind = 'table_amendment'
),

procedural as (
    select
        members.candidate_id,
        list({
            'roll': scored.congress || '-' || scored.session || '-' || scored.chamber || '-' || scored.roll_number,
            'bill_key': scored.bill_key,
            'kind': scored.kind,
            'side': scored.side,
            'position': votes.position,
            'weight': scored.weight,
            'leader_no': scored.leader_no,
            'vote_date': roll_calls.vote_date,
            'title': roll_calls.title,
            'question': roll_calls.question,
            'result': roll_calls.result,
            'source_url': roll_calls.source_url
        } order by roll_calls.vote_date desc, scored.session desc, scored.roll_number desc, scored.bill_key) as votes
    from members
    inner join shown_gates as scored using (bioguide_id)
    inner join {{ ref('votes') }} as votes using (chamber, congress, session, roll_number, bioguide_id)
    inner join {{ ref('roll_calls') }} as roll_calls using (chamber, congress, session, roll_number)
    where votes.position in ('yes', 'no') and scored.bill_key in (select bill_key from {{ ref('swipe_bills') }} where card_kind = 'bill')
    group by members.candidate_id
),

-- A member with no money on file has no row in funding, so no funding score.
money as (
    select
        funding.candidate_id,
        {
            'score': cast(funding.score as double),
            'reason': funding.reason,
            'years': marks.years,
            'corporate_pac_cents': cast(marks.corporate_pac_kept_cents as bigint),
            'aipac_cents': cast(marks.aipac_kept_cents as bigint),
            'udp_for_cents': cast(marks.udp_for_cents as bigint),
            'total_raised_cents': window_totals.total_raised_cents
        } as funding
    from {{ ref('funding') }} as funding
    inner join {{ ref('clean_marks') }} as marks using (congress, candidate_id, mark_kind)
    inner join {{ ref('window_totals') }} as window_totals using (congress, candidate_id, mark_kind)
    where funding.mark_kind = 'current'
    qualify row_number() over (partition by funding.candidate_id order by funding.congress desc) = 1
)

select
    'member-votes/' || members.candidate_id || '.json' as path,
    to_json({
        'schema': 'member-votes/1',
        'candidate_id': members.candidate_id,
        'bioguide_id': members.bioguide_id,
        'filed_thru': lines.filed_thru,
        'votes': coalesce(lines.votes, []),
        'procedural': coalesce(procedural.votes, []),
        'funding': money.funding
    }) as body
from members
left join lines using (candidate_id)
left join procedural using (candidate_id)
left join money using (candidate_id)
