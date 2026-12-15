-- review.json, shaped like model.screens.ReviewScreen: the blind review queue's waiting proposals,
-- oldest proposal first, with who spoke hidden by the rules package's redact macro. Items only one
-- AI read called a promise come after everything else.
with items as (
    select list({
        'item_id': item_id,
        'item_kind': item_kind,
        'source_name': source_name,
        'said_on': said_on,
        'source_url': source_url,
        'exact_text': exact_text,
        'bill_key': bill_key,
        'bill_title': bill_title,
        'bill_summary': bill_summary,
        'proposed_side': proposed_side,
        'match_type': match_type,
        'reasoning': reasoning,
        'proposed_on': proposed_on
    } order by match_type = 'no_bill_one_read', proposed_on, item_id) as items,
        max(proposed_on) as filed_thru
    from {{ ref('review_queue_items') }}
)

select
    'review.json' as path,
    to_json({
        'schema': 'review/1',
        'filed_thru': filed_thru,
        'items': coalesce(items, [])
    }) as body
from items
