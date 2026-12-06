"""Matches approved by hand, for the results matcher.

Keyed by (race_id, ballot name exactly as published) with the
FEC candidate ID as the value. An entry exists only when the
matcher's staged queue proposed the pair and Craig approved
it; entries are added one at a time, never bulk-imported —
the admission rule of the name overrides, applied to matches.
"""

MATCH_OVERRIDES: dict[tuple[str, str], str] = {
    # California 41st District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("CA-41", "Mitch Clemmons"): "H2CA38260",
    # Colorado 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("CO-01", "Critter Milton"): "H0CO03173",
    # Colorado 8th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("CO-08", "Gabe Evans"): "H4CO08034",
    # Georgia 6th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("GA-06", "Lucy McBath"): "H8GA06393",
    # Idaho 2nd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("ID-02", "Ellie Gilbreath"): "H6ID02274",
    # Indiana 5th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("IN-05", "J.D. Ford"): "H6IN05307",
    # Kentucky 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("KY-01", "Drew Williams"): "H6KY01169",
    # Kentucky 4th District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("KY-04", "Jeremy Todd"): "H6KY04205",
    # Kentucky 5th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("KY-05", "Hal Rogers"): "H0KY05015",
    # Louisiana 5th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("LA-05", "Gabe Firment"): "H6LA05317",
    # Maryland 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MD-01", "Andy Harris"): "H8MD01094",
    # Maryland 3rd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MD-03", "Berney Flowers"): "H4MD03149",
    # Michigan 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MI-01", "Doc Kovaly"): "H6MI02257",
    # Michigan 2nd District, Democratic primary: staged for score below threshold;
    # approved by Craig in chat, Dec 4, 2026.
    ("MI-02-DEM", "Ben Ambrose"): "H6MI02216",
    # Michigan 9th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MI-09", "Ray Pooley"): "H6MI09245",
    # Michigan 9th District, Democratic primary: staged for score below threshold;
    # approved by Craig in chat, Dec 4, 2026.
    ("MI-09-DEM", "Ray Pooley"): "H6MI09245",
    # Michigan 8th District, Republican primary: staged for score below threshold;
    # approved by Craig in chat, Dec 4, 2026.
    ("MI-08-REP", "Al Lemmo"): "H0MI13463",
    # Minnesota 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MN-01", "Jake Johnson"): "H6MN01190",
    # Missouri 2nd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("MO-02", "Fred Wellman"): "H6MO02343",
    # Missouri 3rd District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("MO-03", "Bob Onder"): "H4MO03221",
    # North Carolina 4th District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("NC-04", "Mahesh (Max) Ganorkar"): "H2NC06106",
    # North Carolina 8th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NC-08", "Bo Whitehead"): "H6NC08210",
    # North Carolina 8th District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("NC-08", "Mark Harris"): "H4NC08066",
    # New Jersey 1st District: approved by Craig on the review queue, Dec 4, 2026;
    # moved from the "Not A. Norcross" row so his own ballot row carries the match.
    ("NJ-01", "Donald Norcross"): "H4NJ01084",
    # Pennsylvania 16th District: staged for score below threshold; the filing is under
    # his legal name, George J Kelly Jr. Approved by Craig on the review queue, Dec 4, 2026.
    ("PA-16", "Mike Kelly"): "H0PA03271",
    # New Jersey 2nd District: staged for party disagreement; approved by Craig on the review queue, Dec 4, 2026.
    ("NJ-02", "Tim Alexander"): "H6NJ02244",
    # New Jersey 8th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NJ-08", "Rob Menendez"): "H2NJ08232",
    # New Jersey 9th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NJ-09", "Nellie Pou"): "H4NJ09194",
    # New Jersey 9th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NJ-09", "Rosie Pino"): "H6NJ09264",
    # New Mexico 1st District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NM-01", "Didi Okpareke"): "H6NM01129",
    # Nevada 3rd District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("NV-03", "Martin O'Donnell"): "H4NV03225",
    # New York 4th District: staged for party disagreement; approved by Craig on the review queue, Dec 4, 2026.
    ("NY-04", "Blay Tarnoff"): "H6NY04237",
    # New York 15th District: staged for party disagreement; approved by Craig on the review queue, Dec 4, 2026.
    ("NY-15", "Jose Vega"): "H4NY15147",
    # New York 18th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("NY-18", "Jacqueline Auringer"): "H6NY18252",
    # Oklahoma 3rd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("OK-03", "Suzie Byrd"): "H6OK03272",
    # Oregon 4th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("OR-04", "Val Hoyle"): "H2OR04095",
    # Pennsylvania 15th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("PA-15", "Ray Bilger"): "H6PA15181",
    # South Carolina 2nd District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("SC-02", "Zyon Khalifa"): "H6SC02159",
    # Alaska Senate: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("SEN-AK", "Gerald L. Heikes"): "S8AK00140",
    # Minnesota Senate: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("SEN-MN", "Peggy Flanagan"): "S6MN00440",
    # New Jersey Senate: approved by Craig on the review queue, Dec 4, 2026;
    # moved from the surname-only "Murphy" row so the full-name row carries the match.
    ("SEN-NJ", "Justin Murphy"): "S4NJ00532",
    # Texas Senate: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("SEN-TX", "Ted Brown"): "S4TX00888",
    # Texas 6th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("TX-06", "Jake Ellzey"): "H8TX06266",
    # Texas 7th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("TX-07", "Lizzie Pannill Fletcher"): "H8TX07140",
    # Texas 9th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("TX-09", "Alex Mealer"): "H6TX09140",
    # Utah 3rd District: staged for runner-up too close; approved by Craig on the review queue, Dec 4, 2026.
    ("UT-03", "Michael R. Stoddard"): "H2UT03355",
    # Virginia 2nd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("VA-02", "Jen A. Kiggans"): "H2VA02064",
    # Virginia 6th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("VA-06", "Ben L. Cline"): "H8VA06104",
    # Wisconsin 7th District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("WI-07", "Fred Clark"): "H6WI07207",
    # West Virginia 2nd District: staged for score below threshold; approved by Craig on the review queue, Dec 4, 2026.
    ("WV-02", "Ace Parsi"): "H6WV02150",
}
