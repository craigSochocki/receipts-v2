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
        'Kept ' || {{ exact_money('corporate_pac_kept_cents') }} || ' from corporate PACs this term (' || years || ')',
        member_page.link
    from clean inner join member_page using (candidate_id)
    union all
    select candidate_id, 'aipac_kept',
        case when aipac_kept_cents > 0 then {{ prose_money('aipac_kept_cents') }} else 'no' end,
        'Kept ' || {{ exact_money('aipac_kept_cents') }} || ' from AIPAC, earmarks included, this term (' || years || ')',
        member_page.link
    from clean inner join member_page using (candidate_id)
)

select * from facts
