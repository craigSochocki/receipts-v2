-- Lists winners whose money isn't matched yet, in the nightly log. Never blocks (choice 13).
{{ config(severity = 'warn') }}
select * from {{ ref('race_results_unmatched_winners') }}
