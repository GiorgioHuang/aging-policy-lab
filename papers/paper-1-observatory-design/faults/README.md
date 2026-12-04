# Failure-behaviour tests

`fault-tests.md` — output of `hapi fault-tests` and `tests/fault_mutations.py`
on a clean Postgres, GitHub Actions run 47271236364 (`fault-tests.yml`), commit
`2ec45f5`, 2026-12-04. The workflow re-runs on every pipeline or migration change.

Each scenario injects one fault and records the specified behaviour next to the
observed one. Ingestion scenarios use a synthetic connector (its own source and
indicator names); assistant scenarios use a stand-in model client, so no real
source, data or API is involved.

Result: 14/14 scenarios behave as specified. Mutation check: breaking the
citation validator, the per-capita denominator lookup, parser versioning or
content-addressed deduplication makes the guarding scenario fail (4/4).

Scope and limits:
- F14 is a documented limit, not a safeguard: a valid citation id attached to a
  claim the item does not make passes the citation check. Whether cited items
  support claims is measured in the assistant evaluation, not here.
- The web assistant shares the validator rules and test cases with the pipeline
  (`apps/web/lib/citations.ts`); its route is not exercised by these scenarios.
- These tests show the specified behaviour occurs; they do not show the
  specification is complete.
