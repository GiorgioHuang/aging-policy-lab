# Failure-behaviour tests — 14/14 behave as specified

| ID | Group | Fault injected | Specified behaviour | Observed | OK |
|---|---|---|---|---|---|
| F01 | Ingestion | Same payload imported twice | second import is a no-op: one dataset version, no duplicate observations | first created=True, second no_op=True; 1 version(s), 2 count observation(s) | ✓ |
| F02 | Ingestion | Upstream revises a published value (110 → 115) | new dataset version; old observation kept (append-only); the revised value becomes authoritative | 2 versions, 4 count observations, superseded 110 kept=True, authoritative 2024 = 115.0 | ✓ |
| F03 | Ingestion | Same payload, changed parser (parser_version 1 → 2) | re-loaded as a new, traceable dataset version (not skipped as unchanged) | created=True; 2 versions | ✓ |
| F04 | Ingestion | Live source unavailable after a successful live load | falls back to the vendored fixture and reports it; `ingest --live --strict` exits 2; the earlier live value stays authoritative over the newer fixture | fell_back=True; issue logged=True; strict exit 2; authoritative 2023 = 100.0 (fixture had 90) | ✓ |
| F05 | Ingestion | Truncated / malformed payload | the connector fails before any write; nothing is loaded for that source (the CLI reports it and continues with the other sources, exit 1) | raised JSONDecodeError; 0 dataset versions written | ✓ |
| F06 | Ingestion | Invalid values: negative count, share > 100%, suppressed, unknown jurisdiction | invalid rows quarantined with a reported issue; suppressed kept as NULL flagged 'suppressed'; nothing dropped silently | loaded [(None, 'suppressed'), (12.0, 'ok')]; 3 issues reported | ✓ |
| F07 | Ingestion | Per-capita value with no population for its year | no value (never divided by a later year's population; carry-forward ≤ 2 years, and the year used is recorded) | 2015 → None; 2024 → None; 2022 → uses 2020 | ✓ |
| F08 | Reproduction | Reproduce into a non-empty DB; tampered payload; parser drift; source missing from snapshot | each refused with a named reason; nothing loaded | non-empty DB: refused; tampered payload: refused; parser drift: refused; missing source: refused | ✓ |
| F09 | Analytics | Interrupted time series with 2 post-intervention points | refuses: status insufficient_data, no coefficients reported | status insufficient_data; coefficients reported: False | ✓ |
| F10 | Assistant | Draft cites an id that is not in the evidence pack ([L999]) | draft withheld (blocked); the unresolved id is reported | status blocked; draft returned=False; unresolved ['L999'] | ✓ |
| F11 | Assistant | Draft makes a substantive claim without a citation | draft shown, flagged; the uncited sentence is listed | status flagged; uncited listed: 1 | ✓ |
| F12 | Assistant | Topic with no matching evidence (empty pack) | no draft; the model is not called | status empty_pack; model calls 0 | ✓ |
| F13 | Assistant | Model declines to answer | no draft; reported as refusal (no crash, nothing shown as a draft) | status refusal; draft returned=False | ✓ |
| F14 | Assistant | KNOWN LIMIT — valid id cited for a claim the item does not make | passes the citation check (support is NOT checked automatically; measured in the assistant evaluation) | status ok | ✓ |

##[group]Run fresh() { psql -h localhost -U hapi -d postgres -qc "DROP DATABASE IF EXISTS t" -c "CREATE DATABASE t";

## Mutation check

Each mutation breaks one specified behaviour in memory; the scenario guarding it must fail.

- mutation validator: F10 FAILED as it should
- mutation percapita: F07 FAILED as it should
- mutation parser: F03 FAILED as it should
- mutation dedup: F01 FAILED as it should
