import sys
import duckdb

path = sys.argv[1]
con = duckdb.connect()
con.sql(f"create table s as select * from read_csv('{path}', header=true, all_varchar=true)")
print("columns:", [r[0] for r in con.sql("describe s").fetchall()])
print(con.sql("select count(*) rows, count(distinct CMTE_ID) committees from s"))
con.sql("create table d as select * from s where CMTE_ID in (select CMTE_ID from s group by 1 having count(*) > 1)")
print(con.sql("select count(distinct CMTE_ID) dup_committees, count(*) dup_rows from d"))
cols = [r[0] for r in con.sql("describe d").fetchall() if r[0] != "CMTE_ID"]
differs = ", ".join(f"count(*) filter (where n_{i} > 1) as \"{c}\"" for i, c in enumerate(cols))
inner = ", ".join(f"count(distinct coalesce(\"{c}\", '<null>')) n_{i}" for i, c in enumerate(cols))
print("committees whose rows differ, per column:")
row = con.sql(f"select {differs} from (select CMTE_ID, {inner} from d group by 1)").fetchall()[0]
for c, n in zip(cols, row):
    if n:
        print(f"  {c}: {n}")
con.sql("select CMTE_TP, CMTE_DSGN, count(*) from d group by all order by 3 desc").show(max_width=400, max_rows=60)
keep = [c for c in ["CMTE_ID", "CMTE_NM", "CMTE_TP", "CMTE_DSGN", "CMTE_FILING_FREQ", "CAND_ID", "CVG_START_DT", "CVG_END_DT", "TTL_RECEIPTS", "INDV_CONTB", "INDV_ITEM_CONTB", "LINK_IMAGE"] if c in [r[0] for r in con.sql("describe d").fetchall()]]
con.sql(f"select {', '.join(keep)} from d order by CMTE_ID limit 40").show(max_width=400, max_rows=60)
print("committees whose repeated rows carry different figures:")
con.sql(f"""select {', '.join(keep)}, COH_COP, CAND_CNTB from d where CMTE_ID in (
    select CMTE_ID from d group by 1 having count(distinct coalesce(TTL_RECEIPTS, '')) > 1 or count(distinct coalesce(CVG_END_DT, '')) > 1
) order by CMTE_ID""").show(max_width=400, max_rows=60)
print("CVG_END_DT shapes:")
con.sql("select length(CVG_END_DT) len, count(*), min(CVG_END_DT), max(CVG_END_DT) from s group by 1").show()
con.sql("select length(CVG_START_DT) len, count(*), min(CVG_START_DT), max(CVG_START_DT) from s group by 1").show()
