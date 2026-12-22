CREATE TABLE IF NOT EXISTS member_funding (
  congress INTEGER NOT NULL,
  candidate_id TEXT NOT NULL,
  mark_kind TEXT NOT NULL,
  score REAL,
  reason TEXT,
  row_hash TEXT NOT NULL,
  valid_from INTEGER NOT NULL,
  valid_to INTEGER
);

DROP VIEW IF EXISTS ask_member_funding;
CREATE VIEW ask_member_funding AS
SELECT t.congress, t.candidate_id, t.mark_kind, t.score, t.reason
FROM member_funding AS t
CROSS JOIN shown_load AS s
WHERE t.valid_from <= s.load AND (t.valid_to IS NULL OR t.valid_to > s.load);
