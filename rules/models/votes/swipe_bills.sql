-- The cards a visitor swipes, ranked: the same list for everyone, from a published rule (votes plan choices 2 to 6, 9).
--
-- A card is a bill with a counted final vote (passage, concurring in an amendment, adopting a conference report,
-- overriding a veto), or one vote on agreeing to an amendment, which is its own card (choice 3). It qualifies when a
-- funder lobbied on the bill (bill_lobbying), and its vote is in the sitting Congress or the one before (choice 4).
-- Ranked, first to last (choices 5, 6):
--   1. bills with a counted final vote in both chambers, so a visitor's House member and both senators each have a
--      vote; one-chamber bills and amendments come after;
--   2. the closest margin first: a bill's margin is its closer chamber's, |yeas - nays| over (yeas + nays);
--   3. the later vote date;
--   4. the card key, so the same data always ranks the same way.
-- A bill keeps one amendment card, its closest vote, so a bill with many amendment votes (a defense bill has dozens)
-- cannot fill the list; Craig, Dec 9, until amendment purposes are staged and a card says what its amendment does.
-- A chamber's margin is its newest counted final vote on the bill. A roll call with no printed totals (a Speaker
-- election) cannot be ranked and is left out. An amendment vote whose bill the file does not name has no bill to
-- lobby on and stays out until the Senate's amendment_to_document_number is staged.
with totals as (
    select chamber, congress, session, roll_number, yea_total as yea, nay_total as nay
    from {{ ref('stg_house__roll_calls') }}
    union all
    select chamber, congress, session, roll_number, yea_total, nay_total
    from {{ ref('stg_senate__roll_calls') }}
),

counted as (
    select
        kinds.chamber, kinds.congress, kinds.session, kinds.roll_number, kinds.vote_date, kinds.bill_key,
        kinds.swipe_kind, totals.yea, totals.nay
    from {{ ref('roll_call_kinds') }} as kinds
    inner join totals using (chamber, congress, session, roll_number)
    where kinds.swipe_kind is not null
        and kinds.bill_key is not null
        and totals.yea is not null and totals.nay is not null and totals.yea + totals.nay > 0
        and kinds.congress >= (select max(congress) - 1 from {{ ref('roll_call_kinds') }})
),

final_votes as (
    select *
    from counted
    where swipe_kind <> 'amendment'
    qualify row_number() over (
        partition by bill_key, chamber order by vote_date desc, session desc, roll_number desc
    ) = 1
),

bill_cards as (
    select
        bill_key as card_key,
        'bill' as card_kind,
        bill_key,
        case when count(distinct chamber) = 2 then 'both' when max(chamber) = 'H' then 'house' else 'senate' end as chambers,
        min(abs(yea - nay) * 100.0 / (yea + nay)) as margin_pct,
        max(vote_date) as last_vote_date,
        list(struct_pack(
            chamber := chamber, congress := congress, session := session, roll_number := roll_number,
            kind := swipe_kind, yea := yea, nay := nay
        ) order by vote_date, chamber) as roll_calls
    from final_votes
    group by bill_key
),

amendment_cards as (
    select
        bill_key || '/amdt/' || chamber || '-' || congress::varchar || '-' || session::varchar || '-'
            || roll_number::varchar as card_key,
        'amendment' as card_kind,
        bill_key,
        case when chamber = 'H' then 'house' else 'senate' end as chambers,
        abs(yea - nay) * 100.0 / (yea + nay) as margin_pct,
        vote_date as last_vote_date,
        [struct_pack(
            chamber := chamber, congress := congress, session := session, roll_number := roll_number,
            kind := swipe_kind, yea := yea, nay := nay
        )] as roll_calls
    from counted
    where swipe_kind = 'amendment'
    qualify row_number() over (
        partition by bill_key order by abs(yea - nay) * 1.0 / (yea + nay), vote_date desc, roll_number desc, chamber
    ) = 1
),

funders as (
    select
        bill_key,
        count(distinct client_name) as funder_count,
        list(struct_pack(client_name := client_name, committee_id := committee_id, filing_count := filing_count,
            filing_uuids := filing_uuids) order by client_name, committee_id) as funders
    from {{ ref('bill_lobbying') }}
    group by bill_key
),

cards as (
    select * from bill_cards
    union all
    select * from amendment_cards
)

select
    row_number() over (
        order by (cards.chambers = 'both') desc, cards.margin_pct, cards.last_vote_date desc, cards.card_key
    ) as rank,
    cards.card_key,
    cards.card_kind,
    cards.bill_key,
    cards.chambers,
    round(cards.margin_pct, 1) as margin_pct,
    cards.last_vote_date,
    cards.roll_calls,
    funders.funders,
    array_to_string(
        list_transform(cards.roll_calls, lambda roll: (case roll.chamber when 'H' then 'House' else 'Senate' end)
            || ' voted ' || roll.yea::varchar || ' to ' || roll.nay::varchar),
        ' and '
    )
        || case when cards.card_kind = 'amendment' then ', on an amendment to this bill' else '' end
        || '; ' || funders.funder_count::varchar
        || case when funders.funder_count = 1 then ' funder lobbied on it' else ' funders lobbied on it' end as reason
from cards
inner join funders using (bill_key)
