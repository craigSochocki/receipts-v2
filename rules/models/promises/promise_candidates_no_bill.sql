-- Statements on saved campaign pages that commit the speaker to something ahead ("will", "won't",
-- "I'll", "pledge", "vow", "committed to") without naming a bill by number: the promise finder's second
-- reading list (Craig, Dec 15, 2026: "No bill number"). Finding the words is a published rule; whether
-- the statement is a promise, which side it takes and on what are read later, and every one goes to the
-- blind review queue as pending. None skips review, since no bill is named.
with commitments as (
    select
        statement_id,
        candidate_id,
        site,
        page_url,
        exact_text,
        page_sha256,
        saved_at,
        regexp_extract(
            exact_text,
            '\b(will|won''t|won’t|pledges?|pledged|vows?|vowed|promises? to|promised to'
            || '|(am|is|are|remain|remains|stay|stays) committed to|(am|is|are) going to)\b|\b[a-z]+(''|’)ll\b',
            0,
            'i'
        ) as commitment_as_written
    from {{ ref('stg_live__campaign_statements') }}
)

select *
from commitments
where commitment_as_written <> ''
    and statement_id not in (select statement_id from {{ ref('promise_candidates') }})
