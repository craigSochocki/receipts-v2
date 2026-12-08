-- One row per CES survey year: the Dataverse record's version and the license or terms it carries.
-- Read before any response file, so the terms are on file first (challengers and polls plan, Task 2).
select
    cast(regexp_extract(filename, 'ces/(\d{4})/dataset\.json$', 1) as integer) as ces_year,
    json_extract_string(record, '$.data.persistentUrl') as dataset_url,
    json_extract_string(record, '$.data.latestVersion.versionNumber') || '.'
        || json_extract_string(record, '$.data.latestVersion.versionMinorNumber') as dataset_version,
    coalesce(
        json_extract_string(record, '$.data.latestVersion.license.name'),
        json_extract_string(record, '$.data.latestVersion.license')
    ) as license_name,
    json_extract_string(record, '$.data.latestVersion.license.uri') as license_uri,
    json_extract_string(record, '$.data.latestVersion.termsOfUse') as terms_of_use
from read_json_objects(
    '{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/ces/*/dataset.json',
    filename = true
) as raw(record, filename)
