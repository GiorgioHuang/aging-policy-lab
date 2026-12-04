-- ─────────────────────────────────────────────────────────────────────────────
-- 0014 — contract step of 0011: drop the old association/causal `tier`.
--
-- 0011 emptied the column and moved every reader to `evidence_strength`; the web
-- build that stopped reading `tier` is deployed, so the column and its enum go.
-- ─────────────────────────────────────────────────────────────────────────────

ALTER TABLE analysis_finding DROP COLUMN IF EXISTS tier;
DROP TYPE IF EXISTS analysis_tier;
