CREATE TABLE IF NOT EXISTS member_scored_procedural_votes (
  chamber TEXT NOT NULL,
  congress INTEGER NOT NULL,
  session INTEGER NOT NULL,
  roll_number INTEGER NOT NULL,
  bill_key TEXT NOT NULL,
  bioguide_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  side TEXT NOT NULL,
  weight REAL NOT NULL,
  row_hash TEXT NOT NULL,
  valid_from INTEGER NOT NULL,
  valid_to INTEGER
);

DROP VIEW IF EXISTS ask_member_scored_procedural_votes;
CREATE VIEW ask_member_scored_procedural_votes AS
SELECT t.chamber, t.congress, t.session, t.roll_number, t.bill_key, t.bioguide_id, t.kind, t.side, t.weight
FROM member_scored_procedural_votes AS t
CROSS JOIN shown_load AS s
WHERE t.valid_from <= s.load AND (t.valid_to IS NULL OR t.valid_to > s.load);
