-- The funding factor as a published table, archived each night and loaded into D1 for the ask box.
-- The rule lives in rules/rrl/funding.rrl and its model is generated from it in the rules layer
-- (rules/models/factors/funding.sql); this only publishes what the generated model found.
-- DuckDB's round returns a double, so the score is cast to the contract's decimal.
select
    congress,
    candidate_id,
    mark_kind,
    cast(score as decimal(5, 2)) as score,
    reason
from {{ ref('funding') }}
