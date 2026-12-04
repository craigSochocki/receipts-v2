# The Receipts v2

Every person in Congress, and the money behind them, from FEC filings.
A voter guide for 2028, built one layer at a time.

**[VISION.md](VISION.md) is the one document that explains this
project**: what it is, why it is being rebuilt, the principles, and
how it gets built. Read it first.

## Status

The site is live at https://craigsochocki.github.io/receipts-v2/ —
the front page is a receipt: the five most paid off candidates
of the 2026 cycle, itemized as money given to their campaigns
plus money spent for them, the total paid across all marked
candidates, and why the site tracks the three kinds of money
it does; a candidates page shows
spotlight tables of the money around the candidates running in
2026 and the full roster of those candidates, with AIPAC,
United Democracy Project, and corporate PAC money marked per
candidate; the roster sorts by any column, pages 100
candidates at a time, and filters by search, party, state, or
marked money; the data sources page, docs/data.html, carries the pinned
sources plus tables of candidates by office, committee money
by kind, and committees by type and designation, and a
methodology page defines the columns and marks; a results
page grades the front page's most paid off five against the
general election outcomes and the Michigan primary, lists
the Senate winners, and previews the records behind them. The pages fill their tables from JSON
files in docs/ exported from the pinned data. Most sections on
the candidates page collapse from their headings.
Matching the results to the roster is the matcher's work;
the design lives in MATCHER.md.

The 2026 pins live under data/fec/2026/: the committee
master (cm), the candidate master (cn), the candidate-committee
linkage (ccl), and pas2, the committee money for and against
candidates. A GitHub Actions workflow refreshes cm, cn, and
ccl daily, and a second workflow refreshes pas2 weekly on
Mondays; a refresh can also be run by hand (python3 -m
fec.refresh cm 2026). The fec
package reads the three masters into Committee, Candidate, and
Linkage objects, each with validated IDs and plain-English
descriptions of their codes.

Checks run on every push: ruff, mypy, a pytest suite over the
readers, the domain rules, and the money rules, and a step that
reruns every exporter and fails if the committed data files
differ.

Layer 3, election outcomes, has started: the 2026 general
election results are pinned under data/results/2026/ from Call
the Map, read by the results package. Primary results join
state by state: Michigan's are pinned from OpenElections and
read as primary races, each one party's contest for a seat. Also ahead: the candidate summary file
(weball). The tier presets (Strict, Balanced,
Lenient) as a display choice over the corporate PAC figures stay
parked until a pin holds each candidate's total receipts, which
Balanced and Lenient judge corporate money against.
v1 (github.com/craigSochocki/the-receipts) stays live as the
reference while v2 is built.

## The model

A Person is the enduring human. Everything else is a role a
person plays in a context, held by reference, never by
inheritance: a person can hold two roles at once, and roles
end. A Candidate, as the FEC files it, is one candidacy: a
person seeking one office in one cycle. A Race is one contest
for one seat; a Result is one candidacy's finish in one race.
An Election is one election event, and a Race belongs to it:
the Election carries the dimensional facts every race in it
shares — its cycle, its stage (primary, general, runoff), its
date, its level (federal, state, or local), and its
jurisdiction, the state today and a place path below the
state when local races land, since counties, cities, and
school districts are open-ended and can never be an enum.
Stage, date, and jurisdiction are stated once, on the
Election; party stays on the Race, because one primary event
holds both parties' contests. On the results side, office
and district are labels carried from the source, not a
closed enum: local offices and districts are open-ended too.
Ballot measures, when they arrive, are a sibling of Result,
not a Result: a measure has an outcome but no candidacy.
Winning a Result begins a term as a Member, whose votes and
bills are a later layer's data, keyed by Bioguide ID where the
money is keyed by FEC candidate ID. Person is not built yet:
nothing joins across roles today, so the name is the bridge.
It gets built when the first cross-role join lands, the
member-to-candidate crosswalk.

The model, drawn. Solid borders are built; dashed borders are
designed above and not yet built; the Congress boxes are later
layers.

![The data model](assets/data-model.svg)

<!--
The diagram above is rendered from the Mermaid source below.
When the model changes, update the source and re-render:
mmdc -i diagram.mmd -o assets/data-model.svg -b white

```mermaid
flowchart LR
    subgraph FEC["FEC filings"]
        Committee["Committee<br/>key: CommitteeId"]
        Candidacy["Candidacy<br/>key: CandidateId<br/>person_id points to Person"]
        Linkage["Linkage<br/>CandidateId + CommitteeId"]
        Transaction["Transaction<br/>key: sub_id"]
        Money["CandidateMoney<br/>derived at export"]
    end
    subgraph ELX["Elections"]
        Election["Election<br/>cycle, stage, date,<br/>level, jurisdiction"]
        Race["Race<br/>key: (election, race_id)"]
        Result["Result<br/>a candidacy's finish in a race"]
    end
    subgraph PPL["People and Congress"]
        Person["Person<br/>key: PersonId, opaque<br/>Bioguide, GovTrack, OpenSecrets"]
        Member["Member<br/>a Person's term in office"]
        RollCall["Roll call<br/>key: congress + chamber + number"]
        Vote["Vote<br/>a Member's position on a roll call"]
        Bill["Bill<br/>key: congress + type + number"]
    end

    Committee --- Linkage
    Candidacy --- Linkage
    Committee -->|files| Transaction
    Transaction -->|names| Candidacy
    Transaction -->|sums into| Money
    Money -->|about| Candidacy
    Candidacy -->|person_id| Person
    Election -->|contains| Race
    Race -->|finishes in| Result
    Candidacy -.->|the matcher joins| Result
    Person -->|serves as| Member
    Member --> Vote
    RollCall --> Vote
    Bill -->|sponsor, by Bioguide| Person

    classDef designed stroke-dasharray: 6 4
    class Election,Person designed
    classDef future stroke-dasharray: 2 3
    class Member,RollCall,Vote,Bill future
```
-->

## Keys

Every entity has one canonical key. Where a universal external
key exists, the project adopts it; where none exists, the
project mints its own. External IDs are crosswalk data, never
primary keys across sources, and no join depends on a name.

- A Person's key is a PersonId: an opaque number the project
  mints (P000001, P000002, ...), never recycled. It carries no
  meaning, so it can never go stale: names change, districts
  are redrawn, and FEC candidate IDs encode both. All meaning
  lives in the row the ID points to.
- A candidacy's key is its FEC CandidateId, within the
  federal system. A state candidacy's key belongs to its own
  filing system, or it has none; Person is the only join
  across systems. A candidacy links to its Person through the
  crosswalk; one person can hold several candidacies, at once
  and across cycles.
- A committee's key is its FEC CommitteeId, already universal
  across the FEC files.
- A Member is a role a Person plays. The congressional world
  keys members by Bioguide ID, one per person for life, so the
  Bioguide ID lives on the Person's crosswalk entry, and votes
  and bills join through it.
- A race's key is the pair (election, race_id): race_id names
  the seat within its election, built by the project's own
  rule (state, office, district, party), and the election
  supplies the cycle, stage, and jurisdiction that make it
  unique — MI-09 recurs every two years, and in state races
  besides. A publisher's race_id column is a checked
  attribute, not the key.
- A roll call's key, when votes land, is congress, chamber,
  and roll number; a bill's is congress, type, and number.

The crosswalk is a file family like the others: a pinned
source, a reader, and a Person holding the surrogate key and
the external IDs it joins (FEC candidate IDs, Bioguide,
GovTrack, OpenSecrets). The seed source for members is the
@unitedstates congress-legislators dataset, which already maps
Bioguide IDs to FEC candidate IDs. Candidates who never served
gain a Person entry when a join first needs one, added by hand
with its source, the same discipline as the match overrides.

## Rules for working here

See [AGENTS.md](AGENTS.md). The short version: one change per commit,
small pull requests, FEC filings are the source of truth, and no
difference from v1 is ever tuned away.
