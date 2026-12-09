-- One row per bill and funder: the funders (client_funders) whose filings name the bill (bill_mentions), with the
-- filings behind each row. This is only that a funder lobbied on a bill: a filing never says for or against.
select
    mentions.bill_key,
    funders.committee_id,
    funders.client_name,
    count(distinct mentions.filing_uuid) as filing_count,
    list(distinct mentions.filing_uuid order by mentions.filing_uuid) as filing_uuids
from {{ ref('bill_mentions') }} as mentions
inner join (select distinct filing_uuid, client_name from {{ ref('stg_lda__activities') }}) as filings
    using (filing_uuid)
inner join {{ ref('client_funders') }} as funders on filings.client_name = funders.client_name
group by mentions.bill_key, funders.committee_id, funders.client_name
