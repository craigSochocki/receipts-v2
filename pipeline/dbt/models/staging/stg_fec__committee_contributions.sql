-- In pas2 the filer (CMTE_ID) is the committee giving the money; OTHER_ID is the committee receiving it.
select
    CMTE_ID as committee_id,
    TRANSACTION_TP as transaction_type,
    TRANSACTION_PGI as election_code,
    TRAN_ID as transaction_id,
    IMAGE_NUM as image_number,
    NAME as recipient_name,
    {{ to_date('TRANSACTION_DT', '%m%d%Y') }} as contribution_date,
    {{ to_cents('TRANSACTION_AMT') }} as amount_cents,
    nullif(OTHER_ID, '') as other_id,
    nullif(CAND_ID, '') as candidate_id,
    coalesce(MEMO_CD = 'X', false) as is_memo,
    MEMO_TEXT as memo_text,
    FILE_NUM as file_number,
    SUB_ID as source_id,
    {{ file_cycle() }} as cycle,
    'pas2' as source_file
from {{ raw_fec_file('pas2', 'itpas2.txt', [
    'CMTE_ID', 'AMNDT_IND', 'RPT_TP', 'TRANSACTION_PGI', 'IMAGE_NUM', 'TRANSACTION_TP',
    'ENTITY_TP', 'NAME', 'CITY', 'STATE', 'ZIP_CODE', 'EMPLOYER', 'OCCUPATION',
    'TRANSACTION_DT', 'TRANSACTION_AMT', 'OTHER_ID', 'CAND_ID', 'TRAN_ID', 'FILE_NUM',
    'MEMO_CD', 'MEMO_TEXT', 'SUB_ID',
]) }}
