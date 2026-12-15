{{ config(materialized='table') }}
-- Each claim in each written summary sentence (rules/seeds/profile_summaries.csv), checked against tonight's facts.
-- A claim is written [chip text](fact_id); it holds while the chip still contains the fact's shown value as whole
-- words, case aside. A sentence publishes only while every claim in it holds, so a figure that moves or a funder that
-- changes hides the sentence until it is written again (Craig, Dec 15, 2026: "I write it, nightly checks it").
with sentences as (
    select
        candidate_id,
        sentence_no,
        text,
        written_on,
        regexp_extract_all(text, '\[([^\]]+)\]\(([a-z_]+)\)', 1) as chip_texts,
        regexp_extract_all(text, '\[([^\]]+)\]\(([a-z_]+)\)', 2) as fact_ids
    from {{ ref('profile_summaries') }}
),

claims as (
    select
        candidate_id,
        sentence_no,
        text,
        written_on,
        len(fact_ids) as claim_count,
        unnest(range(1, len(fact_ids) + 1)) as place,
        unnest(chip_texts) as chip_text,
        unnest(fact_ids) as fact_id
    from sentences
),

checked as (
    select
        claims.*,
        facts.shown,
        facts.detail,
        facts.link,
        coalesce(
            position(lower(' ' || facts.shown || ' ') in lower(' ' || claims.chip_text || ' ')) > 0, false
        ) as holds
    from claims
    left join {{ ref('profile_facts') }} as facts using (candidate_id, fact_id)
)

select
    *,
    claim_count > 0 and bool_and(holds) over (partition by candidate_id, sentence_no) as sentence_holds
from checked
