select
    CMTE_ID as committee_id,
    TRANSACTION_TP as transaction_type,
    IMAGE_NUM as image_number,
    NAME as contributor_name,
    CITY as city,
    STATE as state,
    ZIP_CODE as zip_code,
    EMPLOYER as employer,
    OCCUPATION as occupation,
    {{ to_date('TRANSACTION_DT', '%m%d%Y') }} as contribution_date,
    {{ to_cents('TRANSACTION_AMT') }} as amount_cents,
    nullif(OTHER_ID, '') as other_id,
    coalesce(MEMO_CD = 'X', false) as is_memo,
    MEMO_TEXT as memo_text,
    FILE_NUM as file_number,
    SUB_ID as source_id,
    'indiv' as source_file
from {{ raw_fec_file('indiv', 'itcont.txt', [
    'CMTE_ID', 'AMNDT_IND', 'RPT_TP', 'TRANSACTION_PGI', 'IMAGE_NUM', 'TRANSACTION_TP',
    'ENTITY_TP', 'NAME', 'CITY', 'STATE', 'ZIP_CODE', 'EMPLOYER', 'OCCUPATION',
    'TRANSACTION_DT', 'TRANSACTION_AMT', 'OTHER_ID', 'TRAN_ID', 'FILE_NUM', 'MEMO_CD',
    'MEMO_TEXT', 'SUB_ID',
]) }}
