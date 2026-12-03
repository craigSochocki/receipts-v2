"""Names shown other than the one the display rule builds.

An entry exists only when the name Candidate.display_name
builds differs from the name the candidate is publicly known
by, that common name is unambiguous (it is the name on their
own campaign), and Craig approved the entry. Entries are added
one at a time, never imported in bulk; this file's history is
the editorial record.

Keys are candidate IDs, because the ID is the identity: two
people can share a filed name, and a refiling can change the
string. A candidate with two candidacies in the cycle needs an
entry per ID, or the site would show the same person two ways.
"""

# The name as filed is noted beside each entry so the list can
# be read without looking anyone up.
DISPLAY_NAME_OVERRIDES: dict[str, str] = {
    "S6TX00388": "Ken Paxton",  # PAXTON, WARREN KENNETH JR.
    "H0KY06104": "Andy Barr",  # BARR, GARLAND ANDY
    "S6KY00286": "Andy Barr",  # BARR, GARLAND ANDY
    "H8AL02171": "Barry Moore",  # MOORE, FELIX BARRY
    "S6AL00476": "Barry Moore",  # MOORE, FELIX BARRY
    "S8GA00180": "Jon Ossoff",  # OSSOFF, T. JONATHAN
    "S4MI00595": "Mike Rogers",  # ROGERS, MICHAEL J
    "H0IA01174": "Ashley Hinson",  # ARENHOLZ, ASHLEY HINSON
    "S6IA00314": "Ashley Hinson",  # ARENHOLZ, ASHLEY HINSON
}
