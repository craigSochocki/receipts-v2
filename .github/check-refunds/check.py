"""Scratch: sizes of FEC's committee-to-committee file and how refunds to PACs are filed."""

import collections
import io
import os
import urllib.request
import zipfile

BASE = "https://www.fec.gov/files/bulk-downloads"
CORP_TYPES = {"Q", "N", "V", "W"}
CORP_ORGS = {"C", "W"}


def fetch(cycle, key):
    path = f"/tmp/{key}{cycle % 100:02d}.zip"
    if not os.path.exists(path):
        urllib.request.urlretrieve(f"{BASE}/{cycle}/{key}{cycle % 100:02d}.zip", path)
    print(key, cycle, "zip MB", round(os.path.getsize(path) / 1e6, 1), flush=True)
    return zipfile.ZipFile(path)


def rows(archive):
    name = archive.namelist()[0]
    info = archive.getinfo(name)
    print("  inner", name, "MB", round(info.file_size / 1e6, 1), flush=True)
    with archive.open(name) as raw:
        for line in io.TextIOWrapper(raw, encoding="latin-1"):
            yield line.rstrip("\n").split("|")


for cycle in (2026, 2024):
    committees = {}
    for r in rows(fetch(cycle, "cm")):
        committees[r[0]] = (r[9], r[12], r[1])  # type, org type, name
    corporate = {cid for cid, (t, o, _) in committees.items() if t in CORP_TYPES and o in CORP_ORGS}
    types = collections.Counter()
    amounts = collections.Counter()
    refunds_to_corp = collections.Counter()
    by_ctype = collections.Counter()
    samples = []
    for r in rows(fetch(cycle, "oth")):
        tp = r[5]
        types[tp] += 1
        amounts[tp] += float(r[14] or 0)
        if tp == "22Z":
            filer_type = committees.get(r[0], ("?",))[0]
            by_ctype[filer_type] += 1
            if r[15] in corporate and filer_type in ("H", "S"):
                refunds_to_corp["rows"] += 1
                refunds_to_corp["dollars"] += float(r[14] or 0)
                if len(samples) < 5:
                    samples.append(r[:9] + r[13:21])
            if not r[15]:
                refunds_to_corp["no_other_id"] += 1
        if tp == "17R" and r[0] in corporate:
            refunds_to_corp["17R rows corp received"] += 1
            refunds_to_corp["17R dollars corp received"] += float(r[14] or 0)
    print("  oth types (top 25):", [(t, n, round(amounts[t])) for t, n in types.most_common(25)])
    print("  22Z by filer committee type:", by_ctype.most_common())
    print("  refunds:", dict(refunds_to_corp))
    for s in samples:
        print("  22Z sample:", s)
    pas_neg = collections.Counter()
    for r in rows(fetch(cycle, "pas2")):
        if r[14] and float(r[14]) < 0:
            pas_neg[(r[5], r[0] in corporate)] += 1
    print("  pas2 negative rows by (type, donor is corporate):", pas_neg.most_common(10))
    for key in ("oth", "cm", "pas2"):
        os.remove(f"/tmp/{key}{cycle % 100:02d}.zip")
