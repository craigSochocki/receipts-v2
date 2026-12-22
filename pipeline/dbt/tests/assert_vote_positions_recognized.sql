-- Blocking: a published vote whose position is null means the file printed a wording the position rule does
-- not know — unless the roll call is one where the filed value is not a position at all. The only such roll
-- call in the House and Senate files is the House's Election of the Speaker, where each member's "vote" is a
-- candidate's name; its roll_call_kind is other and its question names it. Every other null position fails
-- here, naming the roll call and the wording as filed, so a new wording is seen and read deliberately,
-- never silently published as no position (bills remodel step 3; the not_null contract this replaces).
select
    votes.chamber, votes.congress, votes.session, votes.roll_number, votes.member_id, votes.position_as_filed
from {{ ref('votes') }} as votes
inner join {{ ref('roll_calls') }} as roll_calls
    on roll_calls.chamber = votes.chamber and roll_calls.congress = votes.congress
    and roll_calls.session = votes.session and roll_calls.roll_number = votes.roll_number
where votes.position is null
    and not (roll_calls.question = 'Election of the Speaker' and roll_calls.roll_call_kind = 'other')
