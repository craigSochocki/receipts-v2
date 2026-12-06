import os

import duckdb

RAW = os.environ["RECEIPTS_RAW_DIR"] + "/2026"
INDIV_COLUMNS = [
    "CMTE_ID", "AMNDT_IND", "RPT_TP", "TRANSACTION_PGI", "IMAGE_NUM", "TRANSACTION_TP", "ENTITY_TP", "NAME",
    "CITY", "STATE", "ZIP_CODE", "EMPLOYER", "OCCUPATION", "TRANSACTION_DT", "TRANSACTION_AMT", "OTHER_ID",
    "TRAN_ID", "FILE_NUM", "MEMO_CD", "MEMO_TEXT", "SUB_ID",
]
SHOW = dict(max_width=400, max_rows=80)

con = duckdb.connect()
con.sql("attach 'pipeline/.build/receipts.duckdb' as b (read_only)")
names = ", ".join(f"'{c}'" for c in INDIV_COLUMNS)
con.sql(f"""
create table r as
select CMTE_ID committee_id, TRANSACTION_TP tt, ENTITY_TP et, RPT_TP rpt, FILE_NUM::bigint file_num, AMNDT_IND amnd,
    coalesce(MEMO_CD = 'X', false) is_memo,
    cast(strptime(nullif(TRANSACTION_DT, ''), '%m%d%Y') as date) dt,
    cast(cast(nullif(TRANSACTION_AMT, '') as decimal(14, 2)) * 100 as bigint) cents
from read_csv('{RAW}/indiv/itcont.txt', delim='|', header=false, quote='', escape='', all_varchar=true, names=[{names}])
where CMTE_ID in (select committee_id from b.house_committees)
""")
con.sql(f"""
create table s as
with d as (
    select distinct CMTE_ID, CVG_START_DT, CVG_END_DT, INDV_ITEM_CONTB, INDV_UNITEM_CONTB, INDV_CONTB, TTL_RECEIPTS,
        INDV_REF, CAND_CNTB, CAND_LOAN, OTH_CMTE_CONTB, PTY_CMTE_CONTB, TRANF_FROM_OTHER_AUTH_CMTE, OTHER_RECEIPTS
    from read_csv('{RAW}/committee_summary/committee_summary_2026.csv', header=true, all_varchar=true)
)
select CMTE_ID committee_id, cast(strptime(CVG_END_DT, '%Y%m%d') as date) cvg_end,
    {", ".join(f"cast(cast(nullif({c}, '') as decimal(14, 2)) * 100 as bigint) {c.lower()}" for c in
     ["INDV_ITEM_CONTB", "INDV_UNITEM_CONTB", "INDV_CONTB", "TTL_RECEIPTS", "INDV_REF", "CAND_CNTB", "CAND_LOAN",
      "OTH_CMTE_CONTB", "OTHER_RECEIPTS"])}
from d
where CMTE_ID in (select committee_id from b.house_committees)
qualify rank() over (partition by CMTE_ID order by CVG_START_DT) = 1
""")

print("== indiv rows for House committees, by transaction type (memo apart)")
con.sql("""select tt, is_memo, count(*) n, round(sum(cents) / 100) dollars, count(*) filter (where cents % 100 != 0) non_whole_dollar,
  count(*) filter (where cents < 0) negative from r group by all order by abs(sum(cents)) desc""").show(**SHOW)
print("== by entity type, non-memo")
con.sql("select et, count(*) n, round(sum(cents) / 100) dollars from r where not is_memo group by 1 order by 3 desc").show(**SHOW)
print("== amendment indicator, non-memo")
con.sql("select amnd, count(*) n, round(sum(cents) / 100) dollars from r where not is_memo group by 1").show(**SHOW)

VARIANTS = {
    "v0 all non-memo (current)": "not is_memo",
    "v1 v0 minus refunds (22Y/22Z)": "not is_memo and tt not in ('22Y', '22Z')",
    "v2 v1 minus candidate (15C, entity CAN)": "not is_memo and tt not in ('22Y', '22Z', '15C') and coalesce(et, '') != 'CAN'",
    "v3 only 15 and 15E": "not is_memo and tt in ('15', '15E')",
    "v4 only 15, 15E, 11": "not is_memo and tt in ('15', '15E', '11')",
}
for label, where in VARIANTS.items():
    con.sql(f"create or replace table v as select committee_id, sum(cents) cents from r where {where} group by 1")
    for target in ["indv_item_contb", "indv_contb"]:
        con.sql(f"""
        create or replace table g as
        select s.committee_id, coalesce(v.cents, 0) - coalesce(s.{target}, 0) gap, s.{target} summary
        from s left join v using (committee_id)
        """)
        row = con.sql("""select count(*), count(*) filter (where gap = 0), count(*) filter (where abs(gap) < 100),
            count(*) filter (where abs(gap) <= 0.01 * abs(summary) or abs(gap) < 100),
            round(sum(gap) / 100), round(sum(abs(gap)) / 100) from g""").fetchall()[0]
        print(f"{label:45} vs {target:16} committees={row[0]} exact={row[1]} under_$1={row[2]} within_1%={row[3]} net=${row[4] or 0:,.0f} abs=${row[5] or 0:,.0f}")

print("== lag: v2 vs itemized, by how far the latest row trails the summary's coverage end")
con.sql("create or replace table v as select committee_id, sum(cents) cents, max(dt) last_dt, max(file_num) last_file from r where not is_memo and tt not in ('22Y', '22Z', '15C') and coalesce(et, '') != 'CAN' group by 1")
con.sql("""
create or replace table lag as
select s.committee_id, s.cvg_end, v.last_dt, coalesce(v.cents, 0) - coalesce(s.indv_item_contb, 0) gap, s.indv_item_contb summary,
  case when v.last_dt is null then 'no rows' when s.cvg_end - v.last_dt <= 31 then 'a: <=31 days'
       when s.cvg_end - v.last_dt <= 92 then 'b: 32-92 days' else 'c: >92 days' end bucket
from s left join v using (committee_id)
""")
con.sql("""select bucket, count(*) committees, count(*) filter (where gap = 0) exact, count(*) filter (where abs(gap) < 100) under_1,
  count(*) filter (where gap < 0) rows_below, count(*) filter (where gap > 0) rows_above, round(sum(gap) / 100) net
  from lag group by 1 order by 1""").show(**SHOW)
print("== latest report type in indiv vs summary coverage end month (committees with summary)")
con.sql("""
with latest as (select committee_id, arg_max(rpt, file_num) rpt from r where not is_memo group by 1)
select strftime(s.cvg_end, '%Y-%m') cvg_end_month, latest.rpt, count(*) from s left join latest using (committee_id)
where s.cvg_end >= '2026-09-01' group by all order by 1, 3 desc""").show(**SHOW)

print("== per-committee type mix for the 12 largest gaps under v2")
con.sql("create or replace table big as select committee_id, gap from lag order by abs(gap) desc limit 12")
con.sql("""select big.committee_id, big.gap // 100 gap_dollars, r.tt, r.et, r.is_memo, round(sum(r.cents) / 100) dollars, count(*) n
  from big join r using (committee_id) group by big.committee_id, big.gap, r.tt, r.et, r.is_memo
  order by abs(big.gap) desc, big.committee_id, abs(sum(r.cents)) desc""").show(**SHOW)
print("== same 12, summary columns")
con.sql("""select s.committee_id, s.cvg_end, round(s.indv_item_contb / 100) item, round(s.indv_unitem_contb / 100) unitem,
  round(s.indv_ref / 100) refunds, round(s.cand_cntb / 100) cand_cntb, round(s.cand_loan / 100) cand_loan, round(s.ttl_receipts / 100) receipts,
  lag.last_dt from big join s using (committee_id) join lag using (committee_id) order by abs(lag.gap) desc""").show(**SHOW)
print("== committees exact under v2 vs not, by whether their rows carry cents")
con.sql("""with c as (select committee_id, bool_or(cents % 100 != 0) has_cents from r group by 1)
select coalesce(c.has_cents, false) has_cents, count(*), count(*) filter (where gap = 0) exact, count(*) filter (where abs(gap) < 100) under_1
from lag left join c using (committee_id) group by 1""").show(**SHOW)
