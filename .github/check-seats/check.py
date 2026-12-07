import csv
import io
import json
import urllib.request
from collections import Counter, defaultdict

from results.files import FILES, LEGISLATORS

START, END, ELECTION = "2025-01-03", "2027-01-03", "2026-11-03"


def get(url):
    with urllib.request.urlopen(url) as response:
        return response.read()


base = LEGISLATORS.url().rsplit("/", 1)[0]
members = []
for name in ("legislators-current.json", "legislators-historical.json"):
    for member in json.loads(get(f"{base}/{name}")):
        members.append((name, member))
print("roster source:", base)

terms = []
for source, member in members:
    for term in member["terms"]:
        if term["start"] < END and term["end"] > START and term["type"] in ("rep", "sen"):
            terms.append((source, member["id"]["bioguide"], member["name"].get("official_full"), term))
print("119th terms:", len(terms))

house = defaultdict(set)
senate = defaultdict(set)
for source, bioguide, name, term in terms:
    if term["type"] == "rep":
        house[term["state"]].add(term["district"])
    else:
        senate[term["state"]].add(term["class"])
seats = {state: max(max(districts), 1) for state, districts in house.items()}
print("house states:", len(seats), "seats:", sum(seats.values()))
print("APPORTIONMENT", json.dumps(dict(sorted(seats.items()))))
for state, districts in sorted(house.items()):
    expected = set(range(1, seats[state] + 1)) if 0 not in districts else {0}
    if districts != expected:
        print("  district gap or mix:", state, sorted(districts))
print("senate states:", len(senate), "classes:", sum(len(c) for c in senate.values()))
print("CLASSES", json.dumps({state: sorted(c) for state, c in sorted(senate.items())}))

print("\nterms not starting on Jan 3 2025, or ending before the 119th's end:")
for source, bioguide, name, term in sorted(terms, key=lambda t: (t[3]["state"], t[3]["start"])):
    if term["start"] != START or term["end"] < END:
        seat = term.get("district", term.get("class"))
        print(" ", source[12:-5], term["type"], term["state"], seat, bioguide, name, term["start"], term["end"],
              term.get("party"), "how=" + str(term.get("how")), "end-type=" + str(term.get("end-type")))

print("\nsenators whose term ends at the 119th's end, by state:")
ending = Counter(t[3]["state"] for t in terms if t[3]["type"] == "sen" and t[3]["end"] == END and t[0].endswith("current.json"))
print(" ", dict(sorted(ending.items())), "total", sum(ending.values()))

print("\ndelegates and others:", sorted({t[3]["state"] for t in terms if t[3]["type"] == "rep" and t[3]["state"] not in seats or t[3]["state"] in ("DC", "PR", "GU", "VI", "AS", "MP")}))

races = FILES["general"]
rows = list(csv.DictReader(io.StringIO(get(races.url(2026)).decode())))
print("\ncall the map rows:", len(rows), "columns:", list(rows[0]))
print("offices:", Counter(r["office"] for r in rows))
congress = [r for r in rows if r["office"] in ("House", "Senate", "U.S. House", "U.S. Senate")]
print("status x outcome:", Counter((r["office"], r["status"], r["outcome"]) for r in congress))
print("reasons:", Counter(r["reason"] for r in congress if r["reason"]))
print("senate race ids:", sorted({r["race_id"] for r in congress if "SEN" in r["race_id"]}))
print("seats column:", Counter(r.get("seats") for r in congress))
house_ids = sorted({r["race_id"] for r in congress if r["office"] in ("House", "U.S. House")})
print("house races:", len(house_ids), house_ids[:5], [i for i in house_ids if not i[-2:].isdigit()])
for r in congress:
    if r["race_id"].startswith(("SEN-FL", "SEN-OH", "LA-")) or r["outcome"] == "not_final":
        print(" ", {k: r[k] for k in ("race_id", "title", "status", "outcome", "reason", "candidate", "party", "seats")})
