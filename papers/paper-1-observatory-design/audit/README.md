# Provenance audit

`provenance-audit.md` / `.json` — output of `hapi audit` on the Paper 1 snapshot
instance, run on a clean GitHub runner:

- workflow run 47269673662 (`provenance-audit.yml`), 2026-12-04T04:53Z
- code: commit `c684307`
- data: the frozen snapshot of PR #13 (`snapshot/manifest.json`, SHA-256
  `b403da48406e8f921adb269ec9893496a424d166ce9d55331f9888492dd7e5ae`), rebuilt
  with `hapi reproduce`

Re-run: Actions → *Provenance audit* → `snapshot_ref` = the ref holding the snapshot.

## Layers

- **A. Lineage, every observation** — dataset-version checksum = SHA-256 of the
  archived bytes; re-parsing them reproduces the stored value. Not independent of
  the parser.
- **B. Re-derivation from the source** — StatCan tables downloaded again and
  filtered with `pipeline/hapi_pipeline/audit/spec.py` (exact member names written
  from the published tables and indicator definitions, not from connector code);
  a difference is classified as `revised` or `filter_suspect` (the stored value
  equals another member's value); UOM and SCALAR_FACTOR checked on every row;
  per-capita values re-derived from the two upstream counts. NS datasets
  re-aggregated by independent code from the archived bytes (they are archived
  whole, not pre-filtered).
- **C. HAPI** — every stored score recomputed by a second, minimal implementation.

## Result (summary)

| Observations (381) | Count |
|---|---:|
| re-derived from the source — all matched | 334 |
| manual CIHI transcription (no machine-readable upstream; not re-fetched) | 23 |
| unscored Data Hub series (not re-derived) | 17 |
| null (suppressed at source; lineage only) | 7 |

A: 381/381. B: StatCan 317/317, no revisions, no filter suspects; per-capita
50/50; NS waitlist 16/16; NS beds matches nursing-home permanent beds only.
C: 174/174 within ±0.01.

## Findings

1. **NS beds — definition vs implementation.** The value is nursing-home
   permanent beds (8,159); the published definition said "long-term-care /
   residential-care beds" (would be 8,939 with RCF and respite). Definition
   corrected (`d66b9a0`); values unchanged.
2. **"Canada" in survey series excludes the territories.** CCHS, CHSS and
   functional-health series use "Canada (excluding territories)"; the other
   Canada series use "Canada". The manuscript must say which.
3. **Audit spec corrections** (the audit's own errors, fixed from the live
   table's member list): the ADL member name, and the survey tables' national
   GEO label.

## Limits

The 23 CIHI values were transcribed by hand from publications without an API
and are not independently re-derived here. B checks the source as published on
the audit date; for these tables no value had been revised since retrieval.
StatCan's own estimates are not audited (sampling error, methodology).
