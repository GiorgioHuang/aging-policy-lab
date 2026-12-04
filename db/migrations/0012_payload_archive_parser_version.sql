-- ─────────────────────────────────────────────────────────────────────────────
-- 0012 — make a dataset version re-derivable, not just identifiable.
--
-- 1. raw_payload: the exact bytes of every retrieved payload, keyed by their
--    SHA-256. Until now only the checksum was kept, which identifies a payload
--    but cannot be verified or re-parsed once the upstream table is revised.
-- 2. dataset_version.parser_version: a version is (payload bytes, parser). A
--    payload re-parsed by a changed parser (e.g. a wider year filter) was
--    treated as "unchanged" and silently not re-loaded; now it creates a new,
--    traceable dataset version.
-- ─────────────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS raw_payload (
    checksum      text PRIMARY KEY,            -- sha256 hex of content
    content       bytea NOT NULL,
    content_type  text,
    size_bytes    int  NOT NULL,
    first_seen_at timestamptz NOT NULL DEFAULT now(),
    CHECK (size_bytes = octet_length(content))
);
COMMENT ON TABLE raw_payload IS
    'Exact retrieved payload bytes, content-addressed by SHA-256 (dataset_version.checksum).';

ALTER TABLE dataset_version
    ADD COLUMN IF NOT EXISTS parser_version text NOT NULL DEFAULT '1';
COMMENT ON COLUMN dataset_version.parser_version IS
    'Connector parser version that produced this version''s observations from the payload.';

ALTER TABLE dataset_version
    DROP CONSTRAINT IF EXISTS dataset_version_datasource_id_checksum_key;
ALTER TABLE dataset_version
    ADD CONSTRAINT dataset_version_source_checksum_parser_key
        UNIQUE (datasource_id, checksum, parser_version);
