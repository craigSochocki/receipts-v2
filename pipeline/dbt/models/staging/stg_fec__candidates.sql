select
    CAND_ID as candidate_id,
    CAND_NAME as name,
    CAND_PTY_AFFILIATION as party,
    cast(CAND_ELECTION_YR as integer) as election_year,
    CAND_OFFICE_ST as office_state,
    CAND_OFFICE as office,
    CAND_OFFICE_DISTRICT as district,
    CAND_ICI as incumbency,
    {{ file_cycle() }} as cycle,
    'cn' as source_file
from {{ raw_fec_file('cn', 'cn.txt', [
    'CAND_ID', 'CAND_NAME', 'CAND_PTY_AFFILIATION', 'CAND_ELECTION_YR', 'CAND_OFFICE_ST',
    'CAND_OFFICE', 'CAND_OFFICE_DISTRICT', 'CAND_ICI', 'CAND_STATUS', 'CAND_PCC',
    'CAND_ST1', 'CAND_ST2', 'CAND_CITY', 'CAND_ST', 'CAND_ZIP',
]) }}
