# Paper 1 — revision history

Corrections to the software and data behind the manuscript, with what was wrong,
what it affected, and how the fix was verified. Newest first. Commits are on
`main` of https://github.com/GiorgioHuang/aging-policy-lab.

## 2026-12-04 — revision after pre-submission review

The review separated *a safeguard designed into the system* from *a safeguard
shown to work*. Checking each claim against the code found three defects the
manuscript could not show, and they are corrected below.

### 0. Manuscript rewritten (this revision)

New title — *A Provenance-Aware Healthy Aging Policy Observatory: System Design and
Technical Evaluation Using Canadian Public Data* — and new research questions:
provenance correctness, reproducibility, failure behaviour, AI drafting. All numbers
now come from the frozen snapshot of 2026-12-04 (17 sources, 381 observations)
instead of the production database of 2026-10-11 (1,263 observations across all
dataset versions). Removed: ITS estimates from the abstract and results (synthetic
Appendix A instead); "Causal" labels; the claim that an ungrounded citation is "not
representable" (replaced by measured validity and support); "federal" (now
"Canada (national)"); reliance on Papers 2–4 for any conclusion. Added: the
platform comparison (§2.1), the provenance audit, fault tests and assistant
evaluation as results, and a table of the defects the evaluation found (Table 4, now 12 rows; see 0a).

**Weighting result changed.** The 2026-10-11 version reported the Canada–Nova
Scotia ordering reversing under the empirical scheme (51.6 vs 51.7) and called the
two indistinguishable. On the snapshot the national composite is higher under all
three schemes (by 2.6–2.8 points). The domain scores are identical in both
versions; the empirical weights changed, because they are estimated from all
jurisdiction-years, including the historical Care Access scores that the
per-capita correction (1 below) changed. The manuscript reports the ordering as
holding under the three schemes and explains why it is still not read as a
ranking.

### 0a. Snapshot did not freeze the curated inputs

**What was wrong.** `hapi reproduce` loaded the policy library and the literature
from the repository's seed files, not from the snapshot. After two Nova Scotia
bills were added to the library (PR #12), reproduction gave 28 policies instead of
the paper's 26, and the CI check would have failed.

**Fix.** The snapshot now holds `curated/policies.json` and
`curated/literature.json` with their SHA-256 in `curated.json`; reproduce verifies
them and loads only them, and refuses a snapshot without them. For the existing
snapshot the files were taken from commit `4415649`, which produced the expected
tables (identical to the snapshot's `code_commit` `a7ae0b6`). The payload manifest
is unchanged.

**Verification.** Reproduction on `main` after PR #12 again gives tables SHA-256
`08159577…`, byte-identical to `expected/`; a new test checks that a missing or
changed curated file is refused; fault tests 14/14.

### 1. Unit error: analytics reported raw counts under per-capita names

**What was wrong.** Three Care Access indicators are counts with a per-capita
rule: the NS long-term-care waitlist (people waiting), NAICS-623 nursing and
residential care employment (employees), and NS LTC beds. They are stored as
the published counts. HAPI scoring divided them by the 65+ population, but the
analytics layer (trends and interrupted time series) read the stored counts
directly. So an ITS labelled "workforce per 1,000 pop 65+" was estimated on a
headcount. The Data Hub also displayed the counts under the per-1,000 unit.

**Second defect, same path.** The 65+ population series started in 2019, and
the denominator lookup fell back to the *earliest* available year. Workforce
values for 2001–2018 were therefore divided by the 2019 population, in HAPI
scoring as well as in analytics.

**Effect on the manuscript (version of 2026-10-11).** The §7 ITS paragraph
reported, for the NS workforce series, a level change of −728.2 "per 1,000
seniors" (95% CI −1441.2..−15.2); that number is in employees. The waitlist
level change (+614.7) was a count, not adjusted for the growing 65+ population.
Recomputed per 1,000 pop 65+ on the corrected series (production, 2026-12-04):
workforce level change −9.9 (95% CI −17.8..−2.0; 22 pre / 3 post points),
waitlist level change +3.0 (95% CI 0.6..5.5; 12 / 4). Neither estimate appears
in the revised manuscript (see 2).

**Fix.**
- `indicators/percapita.py`: one conversion used by scoring and analytics;
  the denominator is the same year, carried forward at most two years, never
  backward (`a6b15a1`).
- Analytics series are returned in indicator units; each finding stores the
  exact series it was computed on and its unit, and the web charts plot that
  series (`a6b15a1`).
- The population series is loaded from 2001 (Table 17-10-0005) (`a6b15a1`). The
  first production run did not load it, because the payload was unchanged and a
  dataset version was identified by payload checksum alone; a version is now
  (payload, parser version) (`198fa5d`, migration 0012).
- Connector metadata: the stored unit is the count; per 1,000 pop 65+ is the
  reported unit.

**Verification.** Source units: Table 14-10-0202 values are employees (NS ≈
21,000 in 2025) and Table 17-10-0005 values are persons (NS 65+ ≈ 246,600 in
2025); the live tables report `SCALAR_FACTOR = units` and `UOM = Persons` for both
(`hapi inspect` on a GitHub runner, 2026-12-04), consistent with the magnitudes
(a thousands scaling would imply ≈ 21 million NS care workers).
Hand check, production 2025: 21,325 ÷ 246,600 × 1,000 = 86.476, equal to the
stored analytics value and to the HAPI input value. Local fixture check: HAPI
inputs and analytics series agree for every year 2019–2024 (e.g. 2024:
15,780 ÷ 239,758 × 1,000 = 65.816 in both). Tests:
`pipeline/tests/test_percapita.py` (same-year, bounded carry-forward, no backward
carry, analytics series in indicator units).

### 2. "Causal(ITS)" labels removed; ITS moved to a synthetic appendix example

**What was wrong.** An ITS result was labelled `Causal(ITS)` once both segments
had at least three points and its assumptions were attached. Attaching
assumptions makes them visible; it does not establish that they hold. Passing
the minimum-points check establishes computational eligibility, not causal
identification.

**Fix.** Method and evidence strength are separate fields (migrations 0011 and
0014): `method` is `trend` or `its`; `evidence_strength` is `descriptive` or
`demonstration_only`. There is no causal value. The platform's ITS runs are
labelled demonstration only and carry the statement below; the assistant
prompt, web pages and About copy no longer use Association/Causal labels
(`a6b15a1`, `182d6c6`).

The manuscript no longer reports ITS estimates in the main results or abstract.
Appendix A uses a clearly synthetic series with known parameters
(`analytics/synthetic.py`, committed as `data/synthetic_its.csv`) to show
execution (all four true values within their 95% CIs) and refusal (cut to 2
post points → `insufficient_data`, no coefficients). An independent pure-Python
OLS + Newey–West implementation (`pipeline/tests/its_reference.py`, no numpy or
statsmodels) reproduces every coefficient and standard error; it also showed
that the estimator applies no n/(n−k) small-sample correction to the HAC
covariance, which the manuscript now states (`6d8ac1e`).

> This example demonstrates software behavior; it does not estimate a policy
> effect. Passing the minimum-points check establishes computational
> eligibility, not adequate causal identification.

### 3. Citation checking existed in design only

**What was wrong.** The manuscript said a fabricated citation is "structurally
detectable". Nothing detected it: the assistant returned and logged the model's
draft without checking its tags.

**Fix.** A validator runs on every draft, in the web app and the CLI, with the
same rules and the same nine shared test cases (`980acbb`, migration 0013):
every tag must name an item in the evidence pack (an unresolved or malformed
tag withholds the draft, logged as `blocked`), and every substantive sentence
must carry a tag (uncited sentences are flagged). The validator does not check
that a cited item supports the sentence; one shared test case is a valid tag on
an unsupported claim and is expected to pass, to keep that limit explicit.
Support is measured separately (assistant evaluation).

### 4. Provenance and reproducibility

**What was wrong.** Only a payload's checksum was stored, not its bytes, so a
checksum could not be verified and a value could not be re-derived after the
upstream table was revised. The manuscript's numbers came from the production
database, which the public fixtures do not reproduce (several fixtures are
representative samples; e.g. the 2024 NS workforce fixture is 15,780 against
20,748 live).

**Fix.** Raw payload bytes are archived by SHA-256 (migration 0012). A frozen
snapshot (exact payloads + manifest) and `hapi reproduce` rebuild the paper's
tables in an empty database from the snapshot alone, verifying every checksum
and parser version; CI requires the rebuilt tables to match the committed ones
byte for byte (`a7ae0b6`). The manuscript's tables are generated this way.

### 4a. Provenance audit (layers A–C) — results and findings

`audit/` holds the full report. On the snapshot instance (381 observations):
lineage verified for 381/381; 334 values re-derived from the sources by
independent code, all matching (StatCan 317/317, re-downloaded and filtered by
exact member names; NS waitlist 16/16; NS beds 1/1); per-capita values 50/50;
HAPI scores 174/174 recomputed independently. Not re-derived: 23 CIHI values
(manual transcription, no API), 17 values of unscored Data Hub series, 7
suppressed nulls. Findings: the NS beds definition said LTC/residential-care beds
while the value is nursing-home permanent beds (definition corrected,
`d66b9a0`); the survey series' "Canada" excludes the territories (to be stated in
the manuscript).

### 4b. Failure-behaviour tests

`faults/` holds the report: 14 injected faults (duplicate import, upstream
revision, parser change, source outage, malformed payload, invalid values,
missing denominator; reproduction refusals; thin ITS data; unknown citation,
uncited claim, empty evidence pack, model refusal; and the documented limit
that a valid id on an unsupported claim passes). 14/14 behave as specified on a
clean runner; a mutation check confirms the scenarios fail when the behaviour
they guard is broken (4/4). The pipeline assistant now skips the model call for
an empty evidence pack, as the web route already did (`2ec45f5`).

### 4c. Assistant evaluation

`assistant-eval/` holds topics, drafts, packs, labels and reports. 37 drafts on
38 fixed topics (one empty pack, model not called); 0 citations outside the
pack; 1,080 substantive sentences. LLM judge: of 728 cited sentences 93%
supported, 6% partially, 1% not; of 113 uncited factual claims 109 supported,
4 partially. Blind human check on a seeded 20% (146): agreement 0.92, kappa
0.59; the judge is more lenient (human 86% supported where the judge says 92%
on the same sentences). Errors found and corrected along the way: draft requests
could truncate (max_tokens shared with thinking); evidence packs gave policies
only a title and an absent AI summary (now the curated text, web and pipeline);
the first labelling round showed findings without their series or coefficients
(re-labelled in round 2).

### 5. Composite in the domain-profile table; "national", not "federal"

The domain-profile table's "Overall" column was the composite of the latest
period, which covers one domain only (Care Access): 42 / 54 in the 2026-10-11
manuscript. It is now the expert-weighted composite of each jurisdiction's full
profile with its data years (53 / 50 on the frozen snapshot). Canada-level rows
are labelled "Canada (national)": they are national population statistics, not
a measure of federal policy performance.

### 6. Silent degradation of live ingestion

**What was wrong.** From the weekly run of 2026-11-30, StatCan answered every
request from the ingestion runners with HTTP 403. Each StatCan connector fell
back to its fixture, values already loaded live stayed authoritative, and the
workflow reported success.

**Fix.** Connector requests send an honest User-Agent (StatCan answered again
on the next run). `ingest --strict` lists the sources that fell back and the
weekly workflow fails after scoring and analytics have run (`824af24`).
