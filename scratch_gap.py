import os

import duckdb

RAW = os.environ["RECEIPTS_RAW_DIR"] + "/2026"
INDIV_COLUMNS = [
    "CMTE_ID", "AMNDT_IND", "RPT_TP", "TRANSACTION_PGI", "IMAGE_NUM", "TRANSACTION_TP", "ENTITY_TP", "NAME",
    "CITY", "STATE", "ZIP_CODE", "EMPLOYER", "OCCUPATION", "TRANSACTION_DT", "TRANSACTION_AMT", "OTHER_ID",
    "TRAN_ID", "FILE_NUM", "MEMO_CD", "MEMO_TEXT", "SUB_ID",
]
SHOW = dict(max_width=400, max_rows=200)

con = duckdb.connect()
con.sql("attach 'pipeline/.build/receipts.duckdb' as b (read_only)")
con.sql("""
create table f as
select * from b.member_total_gap
where gap_cents > 0 or (itemized_from_rows_cents is not null and not has_summary)
""")
print("== failing committees")
con.sql("""
select committee_id, candidate_id, has_summary, itemized_from_rows_cents / 100 as rows_dollars,
    itemized_from_summary_cents / 100 as summary_dollars, gap_cents / 100 as gap_dollars, coverage_end_date
from f order by gap_cents desc
""").show(**SHOW)
names = ", ".join(f"'{c}'" for c in INDIV_COLUMNS)
con.sql(f"""
create table r as
select CMTE_ID committee_id, TRANSACTION_TP tt, ENTITY_TP et, RPT_TP rpt, AMNDT_IND amnd, FILE_NUM file_num,
    coalesce(MEMO_CD = 'X', false) is_memo, SUB_ID sub_id, TRAN_ID tran_id, NAME name,
    cast(strptime(nullif(TRANSACTION_DT, ''), '%m%d%Y') as date) dt,
    cast(cast(nullif(TRANSACTION_AMT, '') as decimal(14, 2)) * 100 as bigint) cents
from read_csv('{RAW}/indiv/itcont.txt', delim='|', header=false, quote='', escape='', all_varchar=true, names=[{names}])
where CMTE_ID in (select committee_id from f)
""")
print("== failing committees: rows by type, report, amendment, memo")
con.sql("""
select committee_id, tt, rpt, amnd, is_memo, count(*) n, sum(cents) / 100 dollars, count(distinct file_num) files
from r group by all order by committee_id, dollars desc
""").show(**SHOW)
print("== same tran_id filed in more than one file (possible amendment double count), 15/15E non-memo")
con.sql("""
with g as (
    select committee_id, tran_id, count(distinct file_num) files, sum(cents) cents, max(cents) one
    from r where tt in ('15', '15E') and not is_memo and tran_id != ''
    group by all having count(distinct file_num) > 1
)
select committee_id, count(*) repeated_tran_ids, sum(cents - one) / 100 extra_dollars from g group by all order by 3 desc
""").show(**SHOW)
print("== summary columns for failing committees")
con.sql(f"""
select distinct CMTE_ID, CVG_START_DT, CVG_END_DT, INDV_ITEM_CONTB, INDV_UNITEM_CONTB, INDV_CONTB, INDV_REF
from read_csv('{RAW}/committee_summary/committee_summary_2026.csv', header=true, all_varchar=true)
where CMTE_ID in (select committee_id from f) order by 1
""").show(**SHOW)

print("== per failing committee: what could explain the overcount")
con.sql(f"""
with g as (select * from r where tt in ('15', '15E') and not is_memo),
s as (
    select distinct CMTE_ID committee_id, try_strptime(CVG_START_DT, '%Y%m%d')::date cs, try_strptime(CVG_END_DT, '%Y%m%d')::date ce
    from read_csv('{RAW}/committee_summary/committee_summary_2026.csv', header=true, all_varchar=true)
    qualify rank() over (partition by CMTE_ID order by CVG_START_DT) = 1
),
refunded as (
    select ref.committee_id, sum(ref.cents) / 100 refunds_to_itemized_givers
    from r ref where ref.tt = '22Y' and not ref.is_memo
        and exists (select 1 from g where g.committee_id = ref.committee_id and g.name = ref.name)
    group by all
)
select f.committee_id, f.gap_cents / 100 gap,
    sum(case when g.dt < s.cs then g.cents end) / 100 before_coverage,
    sum(case when g.dt > s.ce then g.cents end) / 100 after_coverage,
    count(case when g.dt is null then 1 end) undated,
    count(case when g.cents = f.gap_cents then 1 end) rows_equal_gap,
    count(case when g.cents < 0 then 1 end) negative_rows,
    any_value(refunded.refunds_to_itemized_givers) refunds_to_itemized_givers,
    min(g.dt) first_dt, max(g.dt) last_dt, any_value(s.cs) cs, any_value(s.ce) ce
from f join s using (committee_id) left join g using (committee_id) left join refunded using (committee_id)
group by f.committee_id, f.gap_cents order by gap desc
""").show(**SHOW)
