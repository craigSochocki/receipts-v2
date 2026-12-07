-- Lists this cycle's independent expenditures no candidate's marks can count, in the nightly log. Never blocks.
{{ config(severity = 'warn') }}
select * from {{ ref('outside_spending_unplaced') }}
