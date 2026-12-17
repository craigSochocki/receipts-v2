"""Each linked PAC's donor bloc and the bloc's name, from fec.donor_blocs."""

from fec.donor_blocs import Anchor, Link, bloc_names, blocs_of


def model(dbt, session):
    # Rows go through plain Python: DuckDB's Python functions need numpy, which isn't installed.
    dbt.config(materialized="table")
    links = [Link(*row) for row in dbt.ref("int_pac_links").order("pac_a, pac_b").fetchall()]
    anchor_rows = dbt.ref("donor_bloc_anchors").order("place").project("committee_id, bloc_name")
    anchors = [Anchor(committee_id, bloc_name) for committee_id, bloc_name in anchor_rows.fetchall()]
    blocs = blocs_of(links)
    names = bloc_names(blocs, anchors)
    rows = [(pac, number, names[number]) for pac, number in sorted(blocs.items())]
    session.execute(
        "create or replace temp table int_pac_blocs_rows"
        " (pac_id varchar, bloc_number integer, bloc_name varchar)"
    )
    if rows:
        session.executemany("insert into int_pac_blocs_rows values (?, ?, ?)", rows)
    return session.table("int_pac_blocs_rows")
