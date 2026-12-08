-- CES years whose Dataverse record names no open license (CC0 or CC BY), in the nightly log.
-- No response file from such a year is read until Craig has seen its terms (plan, Task 2).
{{ config(severity = 'warn') }}
select ces_year, license_name, license_uri, terms_of_use
from {{ ref('stg_ces__datasets') }}
where coalesce(license_name, '') not similar to '(CC0|CC BY)( .*)?'
