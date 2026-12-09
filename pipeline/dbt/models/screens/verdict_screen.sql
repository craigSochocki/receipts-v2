-- verdict.json: the ranked swipe cards (rules/models/votes/swipe_bills.sql), shaped like model.screens.VerdictScreen.
-- Each card carries its bill's titles and CRS opening sentence, the counted votes behind it (by roll key, as in
-- roll-calls.json) and the funders who lobbied on the bill with a link to each filing on lda.gov.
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
        congress::varchar || '-' || session::varchar || '-' || chamber || '-' || roll_number::varchar as roll,
        amendment_purpose
    from {{ ref('roll_calls') }}
),

cards as (
    select
        swipe.rank,
        swipe.card_key,
        swipe.card_kind,
        swipe.bill_key,
        bills.title,
        bills.short_title,
        bills.summary_first_sentence,
        bills.congressgov_url,
        swipe.chambers,
        swipe.margin_pct,
        swipe.last_vote_date,
        swipe.reason,
        case when swipe.card_kind = 'amendment' then (
            select purposes.amendment_purpose from purposes
            where purposes.roll = swipe.roll_calls[1].congress::varchar || '-' || swipe.roll_calls[1].session::varchar
                || '-' || swipe.roll_calls[1].chamber || '-' || swipe.roll_calls[1].roll_number::varchar
        ) end as amendment_purpose,
        list_transform(swipe.roll_calls, lambda r: {
            'roll': r.congress::varchar || '-' || r.session::varchar || '-' || r.chamber || '-' || r.roll_number::varchar,
            'chamber': r.chamber,
            'kind': r.kind,
            'yea': r.yea,
            'nay': r.nay
        }) as rolls,
        funders_per_bill.funders
    from {{ ref('swipe_bills') }} as swipe
    inner join {{ ref('bills') }} as bills using (bill_key)
    inner join funders_per_bill using (bill_key)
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
                'congressgov_url': congressgov_url, 'chambers': chambers, 'margin_pct': margin_pct,
                'last_vote_date': last_vote_date, 'reason': reason, 'amendment_purpose': amendment_purpose,
                'rolls': rolls, 'funders': funders
            } order by rank) from cards
        ), [])
    }) as body
