-- A committee's refunds to other committees (FEC transaction type 22Z), from the committee-to-committee file,
-- which the fetch keeps only for these rows. The filer (CMTE_ID) sends the money back; OTHER_ID gets it.
-- A negative amount voids an earlier refund.
select
    CMTE_ID as committee_id,
    nullif(OTHER_ID, '') as refunded_committee_id,
    TRANSACTION_TP as transaction_type,
    {{ to_date('TRANSACTION_DT', '%m%d%Y') }} as refund_date,
    {{ to_cents('TRANSACTION_AMT') }} as amount_cents,
    coalesce(MEMO_CD = 'X', false) as is_memo,
    IMAGE_NUM as image_number,
    FILE_NUM as file_number,
    SUB_ID as source_id,
    {{ file_cycle() }} as cycle,
    'oth' as source_file
from {{ raw_fec_file('oth', 'itoth.txt', [
    'CMTE_ID', 'AMNDT_IND', 'RPT_TP', 'TRANSACTION_PGI', 'IMAGE_NUM', 'TRANSACTION_TP',
    'ENTITY_TP', 'NAME', 'CITY', 'STATE', 'ZIP_CODE', 'EMPLOYER', 'OCCUPATION',
    'TRANSACTION_DT', 'TRANSACTION_AMT', 'OTHER_ID', 'TRAN_ID', 'FILE_NUM',
    'MEMO_CD', 'MEMO_TEXT', 'SUB_ID',
]) }}
where TRANSACTION_TP = '22Z'
