import os

import duckdb

RAW = os.environ["RECEIPTS_RAW_DIR"] + "/2026"
INDIV_COLUMNS = [
    "CMTE_ID", "AMNDT_IND", "RPT_TP", "TRANSACTION_PGI", "IMAGE_NUM", "TRANSACTION_TP", "ENTITY_TP", "NAME",
    "CITY", "STATE", "ZIP_CODE", "EMPLOYER", "OCCUPATION", "TRANSACTION_DT", "TRANSACTION_AMT", "OTHER_ID",
    "TRAN_ID", "FILE_NUM", "MEMO_CD", "MEMO_TEXT", "SUB_ID",
]
SHOW = dict(max_width=400, max_rows=300)

con = duckdb.connect()
con.sql("attach 'pipeline/.build/receipts.duckdb' as b (read_only)")
con.sql("create table f as select * from b.member_total_gap where gap_cents > 0")
names = ", ".join(f"'{c}'" for c in INDV_COLUMNS) if False else ", ".join(f"'{c}'" for c in INDIV_COLUMNS)
con.sql(f"""
create table r as
select CMTE_ID committee_id, TRANSACTION_TP tt, RPT_TP rpt, TRANSACTION_PGI pgi, AMNDT_IND amnd,
    FILE_NUM::bigint file_num, IMAGE_NUM image, TRAN_ID tran_id, SUB_ID sub_id, NAME name, ZIP_CODE zip,
    OTHER_ID other_id, MEMO_TEXT memo_text, coalesce(MEMO_CD = 'X', false) is_memo,
    cast(strptime(nullif(TRANSACTION_DT, ''), '%m%d%Y') as date) dt,
    cast(cast(nullif(TRANSACTION_AMT, '') as decimal(14, 2)) * 100 as bigint) cents
from read_csv('{RAW}/indiv/itcont.txt', delim='|', header=false, quote='', escape='', all_varchar=true, names=[{names}])
where CMTE_ID in (select committee_id from f)
""")
con.sql("create table g as select * from r where tt in ('15', '15E') and not is_memo")

print("== A. filings per committee: each report and how many filings of it the gift rows come from")
con.sql("""
select committee_id, rpt, file_num, any_value(amnd) amnd, count(*) n, sum(cents) / 100 dollars, min(dt) first_dt, max(dt) last_dt
from g group by all order by committee_id, rpt, file_num
""").show(**SHOW)

print("== B. same report type and year in more than one filing (older filings' dollars)")
con.sql("""
with per as (
    select committee_id, rpt, year(max(dt)) yr, file_num, sum(cents) cents
    from g group by committee_id, rpt, file_num
),
ranked as (select *, rank() over (partition by committee_id, rpt order by file_num desc) k from per)
select committee_id, rpt, count(*) filings, sum(case when k > 1 then cents end) / 100 older_filings_dollars
from ranked group by all having count(*) > 1 order by committee_id
""").show(**SHOW)

print("== C. exact duplicate gifts: same name, date and amount on more than one row")
con.sql("""
with d as (
    select committee_id, name, dt, cents, count(*) n, count(distinct file_num) files, count(distinct rpt) rpts,
        string_agg(distinct rpt || '/' || amnd || '/' || file_num, ' ') where_filed
    from g group by committee_id, name, dt, cents having count(*) > 1
)
select committee_id, count(*) gifts, sum((n - 1) * cents) / 100 extra_dollars,
    sum(case when files > 1 then (n - 1) * cents end) / 100 extra_across_filings,
    any_value(where_filed) example
from d group by committee_id order by extra_dollars desc
""").show(**SHOW)

print("== D. memo rows carrying money, by memo text (could be counted elsewhere)")
con.sql("""
select committee_id, tt, left(memo_text, 60) memo_text, count(*) n, sum(cents) / 100 dollars
from r where is_memo group by all order by committee_id, dollars desc
""").show(**SHOW)

print("== E. non-memo gift rows with memo text (possible earmark or reattribution notes)")
con.sql("""
select committee_id, tt, left(memo_text, 60) memo_text, count(*) n, sum(cents) / 100 dollars
from g where coalesce(memo_text, '') != '' group by all order by committee_id, dollars desc
""").show(**SHOW)

print("== F. non-memo gift rows whose donor is an organization or carries an other_id (conduit or committee)")
con.sql("""
select committee_id, tt, other_id, count(*) n, sum(cents) / 100 dollars
from g where coalesce(other_id, '') != '' group by all order by committee_id, dollars desc
""").show(**SHOW)

print("== G. gap vs summary detail")
con.sql(f"""
with s as (
    select distinct CMTE_ID committee_id, CVG_START_DT, CVG_END_DT, INDV_ITEM_CONTB, INDV_UNITEM_CONTB, INDV_REF,
        TTL_RECEIPTS, OTHER_RECEIPTS, TRANF_FROM_OTHER_AUTH_CMTE
    from read_csv('{RAW}/committee_summary/committee_summary_2026.csv', header=true, all_varchar=true)
)
select f.committee_id, f.gap_cents / 100 gap, s.* exclude (committee_id) from f join s using (committee_id) order by gap desc
""").show(**SHOW)
