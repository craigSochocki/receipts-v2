{{ config(materialized='table') }}
-- The facts a member's summary may state, one row per member and fact (docs/superpowers/specs/2026-12-15-member-
-- profile-design.md, portrait). shown is the fact as a sentence states it; a claim in a written summary publishes
-- only while its chip still contains the fact's shown value (profile_summary_claims). detail is what the chip opens
-- to, link where the records behind it live. Every fact is a count or sum of filed records: none says why.
with members as (
    select distinct on (candidate_id) candidate_id, bioguide_id
    from {{ ref('seats') }}
    where candidate_id is not null
    order by candidate_id, congress desc
),

money as (
    select
        members.candidate_id,
        coalesce(totals.individual_itemized_cents, 0) as people_cents,
        coalesce(totals.committee_contributions_cents, 0) as committees_cents,
        coalesce(totals.individual_itemized_cents, 0) + coalesce(totals.committee_contributions_cents, 0) as raised_cents,
        totals.rows_thru
    from members
    inner join {{ ref('candidate_totals') }} as totals using (candidate_id)
),

-- What each committee gave the member, as the profile's funder rows count it: memos left out, refunds netted.
gifts as (
    select
        candidate_id,
        donor_committee_id as committee_id,
        any_value(coalesce(contributor_name, 'Name not filed') order by contribution_date desc nulls last) as name,
        sum(amount_cents) as amount_cents,
        count(*) as gift_count
    from {{ ref('contributions') }}
    where donor_committee_id is not null and not is_memo
    group by candidate_id, donor_committee_id
    having sum(amount_cents) > 0
),

lobbied as (
    select distinct committee_id, bill_key from {{ ref('bill_lobbying') }}
),

-- Bills the member voted on as a whole: passage, concur, conference report, veto override.
voted_bills as (
    select distinct members.candidate_id, roll_calls.bill_key
    from members
    inner join {{ ref('votes') }} as votes on votes.bioguide_id = members.bioguide_id
    inner join {{ ref('roll_calls') }} as roll_calls
        on roll_calls.chamber = votes.chamber and roll_calls.congress = votes.congress
        and roll_calls.session = votes.session and roll_calls.roll_number = votes.roll_number
    where roll_calls.swipe_kind in ('passage', 'concur', 'conference_report', 'veto_override')
        and roll_calls.bill_key is not null
),

funder_bills as (
    select
        gifts.candidate_id,
        gifts.committee_id,
        count(distinct lobbied.bill_key) as lobbied_bills,
        count(distinct voted_bills.bill_key) as voted_bills
    from gifts
    left join lobbied using (committee_id)
    left join voted_bills on voted_bills.candidate_id = gifts.candidate_id and voted_bills.bill_key = lobbied.bill_key
    group by gifts.candidate_id, gifts.committee_id
),

funders as (
    select
        gifts.*,
        funder_bills.lobbied_bills,
        funder_bills.voted_bills,
        row_number() over (partition by gifts.candidate_id order by gifts.amount_cents desc, gifts.name, gifts.committee_id)
            as place
    from gifts
    inner join funder_bills using (candidate_id, committee_id)
),

funder_counts as (
    select candidate_id, count(*) as funders, count(*) filter (where lobbied_bills > 0) as lobbying_funders
    from funders
    group by candidate_id
),

-- The member's roll calls in this Congress and the last, as the profile's "Key votes cast" counts them.
newest as (
    select max(congress) as congress from {{ ref('roll_calls') }}
),

vote_counts as (
    select
        members.candidate_id,
        count(*) as counted,
        count(*) filter (where votes.position <> 'not_voting') as cast_votes
    from members
    inner join {{ ref('votes') }} as votes using (bioguide_id)
    inner join {{ ref('roll_calls') }} as roll_calls using (chamber, congress, session, roll_number)
    inner join newest on votes.congress >= newest.congress - 1
    where roll_calls.swipe_kind is not null
    group by members.candidate_id
),

-- Craig's clean rule, current term: what the member kept from corporate PACs and AIPAC.
clean as (
    select candidate_id, years, corporate_pac_kept_cents, aipac_kept_cents
    from {{ ref('clean_marks') }}
    where mark_kind = 'current' and mark <> 'no_money'
    qualify row_number() over (partition by candidate_id order by congress desc) = 1
),

member_page as (
    select candidate_id, '/receipts/app/member?id=' || candidate_id as link from members
),

-- v2 (Craig, Dec 16, 2026): how the member sits inside their party, votes by topic with money beside them, and
-- ranks against the rest of the chamber. Party breaks and topics count yes and no votes on bills as a whole in this
-- Congress and the last; the party is the rest of the member's party voting yes or no on the same roll call.
party_words as (
    select candidate_id, seat_chamber,
        case seat_party when 'Democrat' then 'Democrat' when 'Republican' then 'Republican' end as one,
        case seat_party when 'Democrat' then 'Democrats' when 'Republican' then 'Republicans' end as many,
        case seat_chamber when 'H' then 'House' when 'S' then 'Senate' end as chamber_word
    from (
        select distinct on (candidate_id) candidate_id, chamber as seat_chamber, party as seat_party
        from {{ ref('seats') }}
        -- The newest seat with votes counted: a member who won a seat in the other chamber is still compared
        -- with the chamber they vote in until the new Congress starts.
        where candidate_id is not null and congress <= (select congress from newest)
        order by candidate_id, congress desc
    )
),

bill_votes as (
    select members.candidate_id, votes.party, votes.position, votes.chamber, votes.congress, votes.session,
        votes.roll_number, roll_calls.vote_date, roll_calls.bill_key,
        coalesce(details.short_title, details.title, roll_calls.title) as bill_title, details.policy_area
    from members
    inner join {{ ref('votes') }} as votes using (bioguide_id)
    inner join {{ ref('roll_calls') }} as roll_calls using (chamber, congress, session, roll_number)
    left join {{ ref('bill_details') }} as details on details.bill_key = roll_calls.bill_key
    inner join newest on votes.congress >= newest.congress - 1
    where roll_calls.swipe_kind in ('passage', 'concur', 'conference_report', 'veto_override')
        and roll_calls.bill_key is not null and votes.position in ('yes', 'no')
),

party_split as (
    select chamber, congress, session, roll_number, party,
        count(*) filter (where position = 'yes') as yes, count(*) filter (where position = 'no') as no
    from bill_votes
    group by all
),

-- The rest of the party: the split without the member's own vote. A party of fewer than 10 voting is left out.
member_votes as (
    select bill_votes.*,
        party_split.yes - (bill_votes.position = 'yes')::int as rest_yes,
        party_split.no - (bill_votes.position = 'no')::int as rest_no,
        (bill_votes.position = 'yes' and party_split.no > party_split.yes - 1)
            or (bill_votes.position = 'no' and party_split.yes > party_split.no - 1) as broke
    from bill_votes
    inner join party_split using (chamber, congress, session, roll_number, party)
    -- Only votes in the member's own chamber count, so a member who moved chambers is compared like for like.
    inner join party_words on party_words.candidate_id = bill_votes.candidate_id
        and party_words.seat_chamber = bill_votes.chamber
    where party_split.yes + party_split.no > 10
),

breaks as (
    select candidate_id, count(*) as counted, count(*) filter (where broke) as broke
    from member_votes
    group by candidate_id
),

-- Ranked within the member's party in their chamber, among members with 100 or more counted votes.
break_ranks as (
    select breaks.candidate_id, breaks.counted, breaks.broke, party_words.many, party_words.chamber_word,
        cast(floor(100.0 * (rank() over (partition by party_words.seat_chamber, party_words.many
            order by breaks.broke / breaks.counted) - 1)
            / count(*) over (partition by party_words.seat_chamber, party_words.many
           )) as bigint) as more_than
    from breaks
    inner join party_words using (candidate_id)
    where breaks.counted >= 100 and party_words.many is not null
),

-- The break where the rest of the party stood most together against the member, the newest first on a tie.
notable_break as (
    select member_votes.*, party_words.one, party_words.many,
        case when member_votes.position = 'yes' then rest_yes else rest_no end as joined
    from member_votes
    inner join party_words using (candidate_id)
    where member_votes.broke and party_words.many is not null and member_votes.bill_title is not null
    qualify row_number() over (partition by candidate_id
        order by abs(rest_yes - rest_no) / (rest_yes + rest_no) desc, vote_date desc, bill_key) = 1
),

topic_votes as (
    select candidate_id, policy_area,
        count(*) as counted,
        count(*) filter (where position = 'yes') as yes,
        sum(rest_yes) as party_yes,
        sum(rest_yes + rest_no) as party_counted
    from member_votes
    where policy_area is not null
    group by all
    having count(*) >= 10
),

-- Funders whose sponsor lobbied on any bill in the topic (LD-2 filings; a filing never says for or against).
topic_funders as (
    select funder_topics.candidate_id, funder_topics.policy_area,
        count(*) as funders, sum(gifts.amount_cents) as amount_cents
    from (
        select distinct gifts.candidate_id, gifts.committee_id, details.policy_area
        from gifts
        inner join lobbied using (committee_id)
        inner join {{ ref('bill_details') }} as details using (bill_key)
        where details.policy_area is not null
    ) as funder_topics
    inner join gifts using (candidate_id, committee_id)
    group by all
),

-- The two topics where the member's yes share differs most from the rest of their party's, by 20 points or more.
topics as (
    select topic_votes.*,
        round(100.0 * yes / counted) as member_pct,
        round(100.0 * party_yes / party_counted) as party_pct,
        row_number() over (partition by candidate_id
            order by abs(1.0 * yes / counted - 1.0 * party_yes / party_counted) desc, policy_area) as place
    from topic_votes
    where party_counted > 0 and abs(1.0 * yes / counted - 1.0 * party_yes / party_counted) >= 0.2
),

topic_facts as (
    select topics.*, case place when 1 then 'topic_one' when 2 then 'topic_two' end as prefix,
        topic_funders.funders, topic_funders.amount_cents as funders_cents
    from topics
    left join topic_funders using (candidate_id, policy_area)
    where place <= 2
),

-- Money ranks against every member of the same chamber with a clean mark: "more than N%", N the share of members
-- below, so the top member reads 99%, never 100%. A percent, not "N in 100": a party or chamber is rarely 100 people.
money_ranks as (
    select clean.candidate_id, party_words.chamber_word, clean.corporate_pac_kept_cents, clean.aipac_kept_cents,
        cast(floor(100.0 * (rank() over (partition by party_words.seat_chamber order by clean.corporate_pac_kept_cents) - 1)
            / count(*) over (partition by party_words.seat_chamber)) as bigint) as corporate_more_than,
        cast(floor(100.0 * (rank() over (partition by party_words.seat_chamber order by clean.aipac_kept_cents) - 1)
            / count(*) over (partition by party_words.seat_chamber)) as bigint) as aipac_more_than
    from clean
    inner join party_words using (candidate_id)
),

facts as (
    select money.candidate_id, 'raised' as fact_id, {{ prose_money('raised_cents') }} as shown,
        {{ exact_money('people_cents') }} || ' from people (itemized) and ' || {{ exact_money('committees_cents') }}
            || ' from committees, in FEC filings' || coalesce(' through ' || strftime(rows_thru, '%b %-d, %Y'), '') as detail,
        member_page.link
    from money inner join member_page using (candidate_id)
    where raised_cents > 0
    union all
    select money.candidate_id, 'committee_share', cast(round(100.0 * committees_cents / raised_cents) as bigint) || '%',
        {{ exact_money('committees_cents') }} || ' of ' || {{ exact_money('raised_cents') }}
            || ' came from committees, the rest from people (itemized)',
        member_page.link
    from money inner join member_page using (candidate_id)
    where raised_cents > 0
    union all
    select candidate_id, 'funder_count', cast(funders as varchar),
        'Committees that gave, refunds netted', '#pf-funders'
    from funder_counts
    union all
    select candidate_id, 'lobbying_funders', cast(lobbying_funders as varchar),
        lobbying_funders || ' of the ' || funders || ' committees that gave have a sponsor that lobbied Congress on a bill',
        '#pf-funders'
    from funder_counts
    union all
    select candidate_id, 'top_funder', name,
        'Gave ' || {{ exact_money('amount_cents') }} || ' in ' || gift_count || case when gift_count = 1 then ' gift' else ' gifts' end
            || ', more than any other committee',
        '#pf-funders'
    from funders where place = 1
    union all
    select candidate_id, 'top_funder_amount', {{ prose_money('amount_cents') }},
        name || ' gave ' || {{ exact_money('amount_cents') }} || ' in ' || gift_count
            || case when gift_count = 1 then ' gift' else ' gifts' end,
        '#pf-funders'
    from funders where place = 1
    union all
    select candidate_id, 'top_funder_lobbied', cast(lobbied_bills as varchar),
        name || '''s sponsor lobbied on ' || lobbied_bills || case when lobbied_bills = 1 then ' bill' else ' bills' end
            || ' (LD-2 filings, lda.gov). A filing never says for or against.',
        '#pf-funders'
    from funders where place = 1 and lobbied_bills > 0
    union all
    select candidate_id, 'top_funder_voted', cast(voted_bills as varchar),
        'The member voted on ' || voted_bills || ' of the ' || lobbied_bills || ' bills ' || name || '''s sponsor lobbied on',
        '#pf-funders'
    -- Only for a member with roll calls on record: a newcomer has cast no votes yet, so "voted on 0" would mislead.
    from funders where place = 1 and lobbied_bills > 0
        and candidate_id in (select vote_counts.candidate_id from vote_counts)
    union all
    select candidate_id, 'votes_cast', cast(cast_votes as varchar),
        'Voted on ' || cast_votes || ' of ' || counted || ' roll calls in this Congress and the last', '#pf-votes'
    from vote_counts
    union all
    select candidate_id, 'votes_counted', cast(counted as varchar),
        counted || ' roll calls in this Congress and the last; the member voted on ' || cast_votes, '#pf-votes'
    from vote_counts
    union all
    select candidate_id, 'corporate_pac_kept',
        case when corporate_pac_kept_cents > 0 then {{ prose_money('corporate_pac_kept_cents') }} else 'no' end,
        'Kept ' || {{ exact_money('corporate_pac_kept_cents') }} || ' from corporate PACs in ' || years
            || ', counting from the race that won this term',
        member_page.link
    from clean inner join member_page using (candidate_id)
    union all
    select candidate_id, 'aipac_kept',
        case when aipac_kept_cents > 0 then {{ prose_money('aipac_kept_cents') }} else 'no' end,
        'Kept ' || {{ exact_money('aipac_kept_cents') }} || ' from AIPAC, earmarks included, in ' || years
            || ', counting from the race that won this term',
        member_page.link
    from clean inner join member_page using (candidate_id)
    union all
    select candidate_id, 'party_breaks', broke || ' of ' || counted,
        'Voted against most of the rest of the ' || many || ' on ' || broke || ' of ' || counted
            || ' votes on bills as a whole in this Congress and the last',
        '#pf-votes'
    from break_ranks
    union all
    select candidate_id, 'party_breaks_rank', more_than || '%',
        'Broke with the party more often than ' || more_than || '% of ' || chamber_word || ' ' || many
            || ' (' || broke || ' of ' || counted || ' votes)',
        '#pf-votes'
    from break_ranks
    union all
    select candidate_id, 'party_break_bill', bill_title,
        'Voted ' || position || ' on ' || strftime(vote_date, '%b %-d, %Y') || '; the rest of the ' || many
            || ' voted ' || rest_yes || ' yes, ' || rest_no || ' no',
        '#pf-votes'
    from notable_break
    union all
    select candidate_id, 'party_break_number',
        case split_part(bill_key, '-', 2)
            when 'hr' then 'H.R. ' when 's' then 'S. ' when 'hjres' then 'H.J.Res. ' when 'sjres' then 'S.J.Res. '
            when 'hres' then 'H.Res. ' when 'sres' then 'S.Res. ' when 'hconres' then 'H.Con.Res. '
            when 'sconres' then 'S.Con.Res. ' end || split_part(bill_key, '-', 3),
        bill_title || ' (' || split_part(bill_key, '-', 1) || 'th Congress)', '#pf-votes'
    from notable_break
    union all
    select candidate_id, 'party_break_vote', 'voted ' || position,
        'Voted ' || position || ' on ' || bill_title, '#pf-votes'
    from notable_break
    union all
    select candidate_id, 'party_break_alone',
        case when joined = 0 then 'the only ' || one else 'one of ' || (joined + 1) || ' ' || many end,
        case when joined = 0 then 'No other ' || one || ' voted ' || position
            else (joined + 1) || ' ' || many || ' voted ' || position end
            || ' on ' || bill_title || '; ' || (rest_yes + rest_no - joined) || ' voted the other way',
        '#pf-votes'
    from notable_break
    union all
    select candidate_id, prefix || '_name', policy_area,
        'Bills Congress.gov files under ' || policy_area, '#pf-votes'
    from topic_facts
    union all
    select candidate_id, prefix || '_yes', yes || ' of ' || counted,
        'Voted yes on ' || yes || ' of ' || counted || ' votes on ' || policy_area || ' bills in this Congress and the last',
        '#pf-votes'
    from topic_facts
    union all
    select candidate_id, prefix || '_party', cast(party_pct as bigint) || '%',
        'The rest of the party voted yes ' || cast(party_pct as bigint) || '% of the time on the same votes', '#pf-votes'
    from topic_facts
    union all
    select candidate_id, prefix || '_funders', cast(funders as varchar),
        funders || ' committees that gave have a sponsor that lobbied on ' || policy_area
            || ' bills (LD-2 filings, lda.gov). A filing never says for or against.',
        '#pf-funders'
    from topic_facts where funders > 0
    union all
    select candidate_id, prefix || '_funders_amount', {{ prose_money('funders_cents') }},
        'Those ' || funders || ' committees gave ' || {{ exact_money('funders_cents') }}, '#pf-funders'
    from topic_facts where funders > 0
    union all
    select candidate_id, 'corporate_pac_rank', corporate_more_than || '%',
        'Kept more corporate PAC money than ' || corporate_more_than || '% of ' || chamber_word
            || ' members, each counted from the race that won their current term',
        '/receipts/app/member?id=' || candidate_id
    from money_ranks where corporate_pac_kept_cents > 0
    union all
    select candidate_id, 'aipac_rank', aipac_more_than || '%',
        'Kept more AIPAC money, earmarks included, than ' || aipac_more_than || '% of ' || chamber_word
            || ' members, each counted from the race that won their current term',
        '/receipts/app/member?id=' || candidate_id
    from money_ranks where aipac_kept_cents > 0
)

select * from facts
