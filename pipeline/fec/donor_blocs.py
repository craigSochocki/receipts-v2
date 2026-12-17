"""Donor blocs: PACs grouped by the donors they share, each group named by a PAC we list.

Two PACs are linked when at least LINK_MIN_DONORS donors gave to both; the link's weight is the
shared donors over the geometric mean of the two PACs' donors, so two big PACs aren't linked just
for being big. Louvain community detection splits the linked PACs into blocs. A bloc takes the
name of the first listed anchor PAC it holds (rules/seeds/donor_bloc_anchors.csv); a bloc with
no anchor is "Other PACs". Craig, Dec 17, 2026: "Name it, show bloc split".
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass

import networkx as nx

# Fixed, so the same filings always make the same blocs.
SEED = 7
RESOLUTION = 1.0
OTHER = "Other PACs"


@dataclass(frozen=True)
class Link:
    pac_a: str
    pac_b: str
    shared_donors: int
    donors_a: int
    donors_b: int

    @property
    def weight(self) -> float:
        return self.shared_donors / math.sqrt(self.donors_a * self.donors_b)


@dataclass(frozen=True)
class Anchor:
    committee_id: str
    bloc_name: str


def blocs_of(links: Iterable[Link]) -> dict[str, int]:
    """Each linked PAC's bloc number; bloc 0 is the bloc with the most PACs."""
    graph = nx.Graph()
    for link in sorted(links, key=lambda link: (link.pac_a, link.pac_b)):
        graph.add_edge(link.pac_a, link.pac_b, weight=link.weight)
    if graph.number_of_nodes() == 0:
        return {}
    communities = nx.community.louvain_communities(graph, weight="weight", resolution=RESOLUTION, seed=SEED)
    ordered = sorted(communities, key=lambda community: (-len(community), min(community)))
    return {pac: number for number, community in enumerate(ordered) for pac in community}


def bloc_names(blocs: dict[str, int], anchors: Iterable[Anchor]) -> dict[int, str]:
    """Each bloc's name: its first anchor in the listed order, else Other PACs."""
    names: dict[int, str] = {}
    for anchor in anchors:
        number = blocs.get(anchor.committee_id)
        if number is not None and number not in names:
            names[number] = anchor.bloc_name
    return {number: names.get(number, OTHER) for number in sorted(set(blocs.values()))}
