-- Each bill of the Congresses fetched, from GovInfo's Bill Status record (stg_govinfo__bills), keyed the way
-- roll_calls.bill_key is: <congress>-<type>-<number>. Kept out of D1 with roll_calls: the ask box does not read bills yet.
select
    {{ receipts_rules.bill_key("congress", "upper(bill_type) || bill_number::varchar") }} as bill_key,
    cast(congress as bigint) as congress,
    bill_type,
    cast(bill_number as bigint) as bill_number,
    title,
    nullif(short_title, '') as short_title,
    nullif(summary_text, '') as summary_text,
    nullif(summary_first_sentence, '') as summary_first_sentence,
    nullif(policy_area, '') as policy_area,
    nullif(sponsor_bioguide_id, '') as sponsor_bioguide_id,
    cast(cosponsor_count as bigint) as cosponsor_count,
    introduced_on,
    latest_action_on,
    nullif(latest_action, '') as latest_action,
    congressgov_url,
    source_url
from {{ ref('stg_govinfo__bills') }}
