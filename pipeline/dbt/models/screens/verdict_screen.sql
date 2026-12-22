-- verdict.json: the ranked swipe cards (rules/models/votes/swipe_bills.sql), shaped like model.screens.VerdictScreen.
-- Each card carries its bill's titles and CRS opening sentence, the counted votes behind it (by roll key, as in
-- roll-calls.json), the issue dial it answers to (bill_issues), how each money group's members voted on them (int_member_groups) and the funders who lobbied on the
-- bill with a link to each filing on lda.gov.
with filing_urls as (
    select distinct filing_uuid, filing_document_url from {{ ref('stg_lda__activities') }}
),

filings_per_funder as (
    select
        lobbied.bill_key,
        lobbied.client_name,
        list(distinct filing_urls.filing_document_url order by filing_urls.filing_document_url) as filings
    from (
        select bill_key, client_name, unnest(filing_uuids) as filing_uuid
        from {{ ref('bill_lobbying') }}
    ) as lobbied
    inner join filing_urls using (filing_uuid)
    group by lobbied.bill_key, lobbied.client_name
),

funders_per_bill as (
    select
        bill_key,
        list({
            'client_name': client_name,
            'filing_count': len(filings),
            'filings': filings
        } order by client_name) as funders
    from filings_per_funder
    group by bill_key
),

purposes as (
    select
        roll_calls.congress::varchar || '-' || roll_calls.session::varchar || '-' || roll_calls.chamber
            || '-' || roll_calls.roll_number::varchar as roll,
        roll_calls.amendment_key,
        amendments.purpose as amendment_purpose
    from {{ ref('roll_calls') }} as roll_calls
    left join {{ ref('amendments') }} as amendments using (amendment_key)
),

card_rolls as (
    select card_key, unnest(roll_calls) as roll from {{ ref('swipe_bills') }}
),

group_counts as (
    select
        card_rolls.card_key,
        member_groups.money_group,
        count(*) filter (where votes.position = 'yes') as yes,
        count(*) filter (where votes.position = 'no') as no,
        count(*) filter (where votes.position not in ('yes', 'no')) as other
    from card_rolls
    inner join {{ ref('votes') }} as votes
        on votes.chamber = card_rolls.roll.chamber and votes.congress = card_rolls.roll.congress
        and votes.session = card_rolls.roll.session and votes.roll_number = card_rolls.roll.roll_number
    inner join {{ ref('int_member_groups') }} as member_groups using (bioguide_id)
    group by card_rolls.card_key, member_groups.money_group
),

blocs_per_card as (
    select
        swipe.card_key,
        list({
            'group': groups.name,
            'yes': coalesce(group_counts.yes, 0),
            'no': coalesce(group_counts.no, 0),
            'other': coalesce(group_counts.other, 0)
        } order by groups.position) as blocs
    from {{ ref('swipe_bills') }} as swipe
    cross join (values ('aipac', 1), ('corporate', 2), ('other', 3), ('none', 4)) as groups(name, position)
    left join group_counts on group_counts.card_key = swipe.card_key and group_counts.money_group = groups.name
    group by swipe.card_key
),

cards as (
    select
        swipe.rank,
        swipe.card_key,
        swipe.card_kind,
        swipe.bill_key,
        details.title,
        details.short_title,
        details.summary_first_sentence,
        details.congressgov_url,
        bill_issues.issue,
        swipe.chambers,
        swipe.margin_pct,
        swipe.last_vote_date,
        swipe.reason,
        case when swipe.card_kind = 'amendment' then (
            select purposes.amendment_purpose from purposes
            where purposes.roll = swipe.roll_calls[1].congress::varchar || '-' || swipe.roll_calls[1].session::varchar
                || '-' || swipe.roll_calls[1].chamber || '-' || swipe.roll_calls[1].roll_number::varchar
        ) end as amendment_purpose,
        case when swipe.card_kind = 'amendment' then (
            select purposes.amendment_key from purposes
            where purposes.roll = swipe.roll_calls[1].congress::varchar || '-' || swipe.roll_calls[1].session::varchar
                || '-' || swipe.roll_calls[1].chamber || '-' || swipe.roll_calls[1].roll_number::varchar
        ) end as amendment_key,
        list_transform(swipe.roll_calls, lambda r: {
            'roll': r.congress::varchar || '-' || r.session::varchar || '-' || r.chamber || '-' || r.roll_number::varchar,
            'chamber': r.chamber,
            'kind': r.kind,
            'yea': r.yea,
            'nay': r.nay
        }) as rolls,
        funders_per_bill.funders,
        blocs_per_card.blocs
    from {{ ref('swipe_bills') }} as swipe
    inner join {{ ref('bill_details') }} as details using (bill_key)
    left join {{ ref('bill_issues') }} as bill_issues using (bill_key)
    inner join funders_per_bill using (bill_key)
    inner join blocs_per_card using (card_key)
)

select
    'verdict.json' as path,
    to_json({
        'schema': 'verdict/1',
        'filed_thru': (select max(last_vote_date) from cards),
        'lobbying_retrieved_on': (select max(retrieved_on) from {{ ref('stg_lda__activities') }}),
        'cards': coalesce((
            select list({
                'rank': rank, 'card_key': card_key, 'card_kind': card_kind, 'bill_key': bill_key, 'title': title,
                'short_title': short_title, 'summary_first_sentence': summary_first_sentence,
                'congressgov_url': congressgov_url, 'issue': issue, 'chambers': chambers, 'margin_pct': margin_pct,
                'last_vote_date': last_vote_date, 'reason': reason, 'amendment_purpose': amendment_purpose,
                'amendment_key': amendment_key,
                'rolls': rolls, 'funders': funders, 'blocs': blocs
            } order by rank) from cards
        ), [])
    }) as body
