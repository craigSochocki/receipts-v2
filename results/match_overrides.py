"""Matches approved by hand, for the results matcher.

Keyed by (race_id, ballot name exactly as published) with the
FEC candidate ID as the value. An entry exists only when the
matcher's staged queue proposed the pair and Craig approved
it; entries are added one at a time, never bulk-imported —
the admission rule of the name overrides, applied to matches.
"""

MATCH_OVERRIDES: dict[tuple[str, str], str] = {}
