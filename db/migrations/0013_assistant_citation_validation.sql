-- ─────────────────────────────────────────────────────────────────────────────
-- 0013 — record citation validation for every assistant draft.
--
-- Each generated draft is checked against its evidence pack (resolution: every
-- tag names a pack item; coverage: every substantive sentence is tagged). The
-- report is stored with the draft. A draft with an unresolved tag is withheld
-- and logged as status 'blocked'. Validation does not check that a cited item
-- supports the sentence; that is measured by the assistant evaluation.
-- ─────────────────────────────────────────────────────────────────────────────

ALTER TABLE assistant_log ADD COLUMN IF NOT EXISTS validation jsonb;

ALTER TABLE assistant_log DROP CONSTRAINT IF EXISTS assistant_log_status_check;
ALTER TABLE assistant_log ADD CONSTRAINT assistant_log_status_check
    CHECK (status IN ('ok', 'blocked', 'empty_pack', 'refusal', 'error'));

COMMENT ON COLUMN assistant_log.validation IS
    'Citation report: verdict (pass|flagged|blocked), unresolved tags, uncited sentences.';
