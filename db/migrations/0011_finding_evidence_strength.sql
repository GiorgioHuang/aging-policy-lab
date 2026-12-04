-- ─────────────────────────────────────────────────────────────────────────────
-- 0011 — separate the analytic METHOD from the STRENGTH OF EVIDENCE.
--
-- The old `tier` column ('association' | 'causal') labelled an interrupted time
-- series 'causal' once it had enough points and attached assumptions. Attaching
-- assumptions makes them visible; it does not establish that they hold, and
-- passing the minimum-points check establishes computational eligibility, not
-- causal identification. So:
--   * `method`            says how a result was computed ('trend', 'its', …);
--   * `evidence_strength` says what it can support:
--       'descriptive'         — a trend / co-movement, no causal interpretation;
--       'demonstration_only'  — a design run to show software behaviour; it does
--                               not estimate a policy effect.
-- No value means "causal". Adding one later needs a reviewed identification
-- strategy and a new migration, not a threshold.
-- ─────────────────────────────────────────────────────────────────────────────

ALTER TABLE analysis_finding
    ADD COLUMN IF NOT EXISTS evidence_strength text;

UPDATE analysis_finding
   SET evidence_strength = CASE WHEN method = 'trend' THEN 'descriptive'
                                ELSE 'demonstration_only' END
 WHERE evidence_strength IS NULL;

ALTER TABLE analysis_finding
    ALTER COLUMN evidence_strength SET NOT NULL,
    ADD CONSTRAINT analysis_finding_evidence_strength_check
        CHECK (evidence_strength IN ('descriptive', 'demonstration_only'));

-- Expand/contract: the running web app still reads `tier` until the new build is
-- deployed, so the column is emptied here (no row keeps a 'causal' label) and
-- dropped in 0012 once nothing reads it.
ALTER TABLE analysis_finding ALTER COLUMN tier DROP NOT NULL;
UPDATE analysis_finding SET tier = NULL;

COMMENT ON TABLE analysis_finding IS
    'Auditable analytic results. method = how it was computed; evidence_strength = '
    'what it can support (descriptive | demonstration_only). No result is labelled causal.';
COMMENT ON COLUMN analysis_finding.evidence_strength IS
    'descriptive: trend/co-movement only. demonstration_only: shows software behaviour, '
    'does not estimate a policy effect.';
