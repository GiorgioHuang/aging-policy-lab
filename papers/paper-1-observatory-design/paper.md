# A Provenance-Aware Healthy Aging Policy Observatory: System Design and Technical Evaluation Using Canadian Public Data

**Quangui Huang (Giorgio)**¹

¹ Independent researcher; Healthy Aging Intelligence Lab (HAIL) — an independent
research initiative. Correspondence via
https://github.com/GiorgioHuang/aging-policy-lab

*Preprint. Draft — not peer reviewed.*

---

## Abstract

**Background.** Platforms that monitor aging policy publish indicator values,
composite scores and, increasingly, machine-written summaries. They rarely document
whether a published value can be traced to the source payload it came from, whether
a third party can rebuild it, or how the system behaves when an input fails.

**Objective.** To describe the design of a provenance-aware observatory for
healthy-aging policy and to evaluate, on Canadian public data, whether its
provenance, reproducibility and failure-handling properties hold in practice.

**Methods.** The system binds every observation to an archived source payload
(SHA-256) and parser version, rebuilds its published tables from a frozen snapshot,
specifies its behaviour under failure, and checks that an AI-drafted review cites
only items of a fixed evidence pack. We evaluated a frozen instance (17 sources, 381
observations; Canada at the national level and Nova Scotia) with a three-layer
provenance audit, a clean-room reproduction run in continuous integration, 14
injected faults with a mutation check, and an evaluation of 37 AI drafts by a
language-model judge and blind human labelling of a 20% sample. We compared the
design with nine existing platforms.

**Results.** Lineage resolved for 381/381 observations; 334 values re-derived from
the sources by independent code all matched, and 47 could not be re-derived (23
manual transcriptions, 17 unscored series, 7 suppressed). All 174 index scores were
recomputed independently. The tables were rebuilt byte for byte. All 14 faults
produced the specified behaviour, and all 4 mutations were detected. Drafts
contained no citation outside the pack. The judge rated 93% of 728 cited sentences
supported; on the human-labelled sample the human rated 86% supported against the
judge's 92% (Cohen's κ 0.59). The evaluation also exposed defects in the earlier
version, including a unit error in the analytics layer and a silent fallback to
stored fixtures; both were corrected.

**Conclusions.** Provenance, reproducibility and failure behaviour can be specified
and tested as properties of a policy observatory. A citation that resolves is not a
citation that supports, so support must be measured separately. The instance covers
two jurisdictions and is a prototype.

**Keywords:** healthy aging; health informatics; data provenance; reproducibility;
policy monitoring; composite indicators; large language models; citation
verification; Canada; Nova Scotia.

---

## 1. Introduction

### 1.1 Motivation

Canada's population is aging, and governments respond with policy on home care,
long-term care (LTC), income support, dementia and digital inclusion. Researchers
and analysts who track these policies work from published statistics held by
several agencies (Statistics Canada, the Canadian Institute for Health Information
(CIHI), provincial open-data portals) and, increasingly, from summaries written with
the help of large language models (LLMs).

Three properties determine whether such evidence can be checked by someone other
than its producer:

1. **Provenance.** Can a published value be traced to the exact source payload it
   was computed from, including the source's vintage and the transformation applied?
2. **Reproducibility.** Can a third party rebuild the published numbers from the
   same inputs and obtain the same result?
3. **Failure behaviour.** When a source is unavailable, a payload is malformed, data
   are too thin for a method, or an AI draft cites something it should not, does the
   system refuse, flag or record the problem, or does it degrade silently?

These properties are seldom documented by the platforms that monitor aging (§2).
This paper describes an observatory designed around them and evaluates whether they
hold.

### 1.2 Scope: what this paper claims and does not claim

The paper evaluates the *system*, not the policies it records. It reports no policy
effect: the platform's interrupted-time-series (ITS) module is described as software,
and its behaviour is shown on a synthetic series (Appendix A). It does not validate
the composite index as a measure of healthy aging; the index appears as an instance
on which the system's sensitivity reporting is exercised. It does not claim that the
AI assistant is accurate in general; it measures, on a fixed topic set, how often the
assistant's cited sentences are supported by the evidence they cite. Each statement
below rests on evidence produced for this paper and archived with it.

### 1.3 Research questions

- **RQ1 (Provenance correctness).** Does every stored value resolve to an archived
  source payload, and does independent re-derivation from the sources reproduce the
  stored values?
- **RQ2 (Reproducibility).** Can the paper's tables be rebuilt from a frozen
  snapshot alone, in an empty database, by a third party?
- **RQ3 (Failure behaviour).** Under injected faults in ingestion, reproduction,
  analytics and AI drafting, does the system behave as specified?
- **RQ4 (AI drafting).** How often does a cited sentence in an AI-drafted review say
  only what its cited evidence says, and how well does an automated judge agree with
  a human on that question?

### 1.4 Contributions

1. **A provenance design that can be checked:** each observation is bound to the
   archived bytes of the payload it was parsed from and to the parser version used,
   with a three-layer audit (lineage, independent re-derivation, independent
   recomputation of index scores) that tests it.
2. **Reproducibility from a frozen snapshot:** a command that rebuilds the paper's
   tables in an empty database from the snapshot alone, verifies every checksum and
   parser version, and is run in continuous integration against the committed
   expected output.
3. **Specified and tested failure behaviour:** 14 fault scenarios across ingestion,
   reproduction, analytics and AI drafting, a mutation check showing the scenarios
   detect the faults they guard against, and a record of the defects the evaluation
   found in the system itself.

Two further results are reported as instances of the design: a weighting-sensitivity
report for the composite index (§5.5), and an evaluation of the AI drafting layer
that separates citation validity from citation support (§5.4).

## 2. Related platforms and literature

### 2.1 Existing platforms

We compared nine platforms chosen before scoring in three groups: aging indices and
data portals (HelpAge's Global AgeWatch Index [5], the Active Ageing Index [6, 7],
the Gateway to Global Aging Data [8], WHO's Ageing Data portal [9]); Canadian
health-data reporting (PHAC Health Infobase [10], CIHI's Seniors and aging dashboard
[11]); and platforms known for data practice or policy tracking that are not
aging-specific (Our World in Data [12], the Oxford COVID-19 Government Response
Tracker, OxCGRT [13], and the European Observatory on Health Systems and Policies
[14]). Each platform was scored on six dimensions with predefined levels, from its
own public documentation; every cell is backed by a URL and a quotation, with its
verification status, in the archive (`related-platforms/`). Table 1 condenses the
result.

**Table 1.** Platform comparison (public documentation, accessed 4 December 2026).
Provenance levels: 1 report-level citation; 2 indicator-level source; 3 value-level
lineage. "n.d." = not documented where we looked, which is not the same as absent.

| Platform | Aging focus | Canada | Provenance | Code public / inputs versioned / rebuild documented | Revisions and failures documented | Composite weighting sensitivity | AI-written text |
|---|---|---|---|---|---|---|---|
| Global AgeWatch Index | yes | national | 2 | n.d. / n.d. / n.d. | exclusions for missing data | n.d. (producer) | none found |
| Active Ageing Index | yes | none found | 2\* | n.d. / n.d. / n.d. | n.d. | third-party only\* | none found |
| Gateway to Global Aging Data | yes | none found | 2 | n.d. / versioned outputs / n.d. | non-comparability per variable | n/a | none found |
| WHO Ageing Data portal | yes | national | 2 | n.d. / n.d. / n.d. | comparability breaks noted | n/a | none found |
| PHAC Health Infobase | partly | national, provincial | 2 | n.d. / n.d. / no | re-extraction, suppression, CV rules | n/a | none |
| CIHI Seniors and aging | yes | national to facility | 2 + data notes | n.d. / n.d. / no | method changes, suppression | n/a | none public |
| Our World in Data | no | national | 3 (snapshot file) | yes / yes / yes | change detection, chart review | n/a | internal tools only |
| OxCGRT | no | national, provincial | archived source per change | no / git history / n.d. | missing-indicator rule, recoding log | robustness in working paper\* | none found |
| European Observatory | no | national | 1 | no / no / no | new editions | n/a | none found |
| **This observatory** | yes | national, Nova Scotia | 3 (per value) | yes / yes / yes | 14 tested faults | reported (§5.5) | drafts with citation check and evaluation |

\* From secondary sources; the primary documents could not be retrieved
(automated-access challenge).

Two observations follow. First, no single property of this design is new. Our
World in Data publishes its processing code, keeps its own snapshots of upstream
data with checksums and documents public rebuilds, at a scale and maturity this
prototype does not have; OxCGRT archived the source page of every coding change;
PHAC and CIHI document revisions and small-cell suppression more fully than we do.
Second, among the aging-specific platforms reviewed, provenance is documented at the
indicator level at best and no processing code is published; the two composite
indices have not been updated since 2015 and 2018. What we did not find in any of
the nine is the combination this paper evaluates: value-level lineage to an archived
payload, a documented rebuild, a reported weighting sensitivity, and an AI drafting
layer whose output is checked and evaluated. The comparison is limited to public
documentation; a platform may do more internally.

### 2.2 Provenance and reproducibility

Provenance models such as W3C PROV [17] describe how an entity was derived; FAIR
principles [16] set expectations for findable, reusable data. Reproducible
computational research is commonly framed as publishing code and data sufficient to
regenerate results [18, 19]. We adopt these ideas at the granularity of a single
published value, and we test them rather than assert them: a lineage chain that
exists in the schema is a design property, and whether re-derivation from the source
reproduces the stored value is an empirical one. Fault injection with a mutation
check [20] is borrowed from software testing to show that the tests could fail.

### 2.3 Composite indicators

Composite indices of aging [5, 6] aggregate domain scores under chosen weights. The
OECD/JRC handbook [3] and Saisana et al. [4] recommend reporting how results depend
on such choices. The present system reports composites under three weighting schemes
and states whether a comparison holds under all of them; it does not claim the index
is valid.

### 2.4 LLM drafting with citations

Retrieval-augmented generation [21] lets a model draft from a fixed corpus. Work on
citation evaluation distinguishes whether a cited source supports the statement
(citation recall) from whether each citation is relevant (precision) [22, 23].
LLM-as-judge evaluation is common [24], but models may favour text they generated
[25], so a human check of the judge is needed. Agreement is summarised with Cohen's
κ [26], which is depressed when one label dominates [28]; Gwet's AC1 [27] is
reported alongside.

## 3. System design

### 3.1 Overview

The observatory is organised as a cycle of six stages: observations are ingested
from public sources, assembled into evidence, normalised into indicators, linked to
policies, followed as outcomes over time, and returned as drafted syntheses that
motivate new observations (Figure 1). The cycle is a policy-level analogue of a
learning health system [15]. It is used here as an organising frame for the modules;
the paper's claims rest on the evaluation in §5, not on the frame.

![Figure 1](figures/intelligence-cycle.png)

> **Figure 1.** Organising frame. Six stages form a loop; the labels mark where each
> research question is tested: RQ1 provenance (Observation → Evidence), RQ2
> reproducibility (Evidence → Indicator), RQ3 failure behaviour (all stages; shown at
> Outcome, where thin data are refused), RQ4 AI drafting (Feedback), and the
> weighting-sensitivity instance (Indicator).

Five modules realise the stages (Figure 2): a **Policy Library** of versioned policy
records; a **Data Hub** of source connectors; an **Indicator** layer that computes
the Healthy Aging Policy Index (HAPI); an **Analytics** layer for descriptive trends
and a demonstration-only ITS module; and an **AI research assistant** that drafts
cited reviews from a fixed evidence pack.

![Figure 2](figures/system-context.png)

> **Figure 2.** System context: public sources flow into the five modules.

### 3.2 Architecture

The platform is a monorepo (Figure 3): a Python pipeline for ingestion, scoring,
analysis, auditing and reproduction; a PostgreSQL schema with forward-only
migrations; and a Next.js/TypeScript web application that reads what the pipeline
stored. A number shown in the web application is never computed in the browser; it
renders a stored record with its lineage. The citation validator exists in both
Python and TypeScript, and both implementations run the same nine shared test cases.

![Figure 3](figures/architecture.png)

> **Figure 3.** Architecture: the pipeline writes to PostgreSQL; the web application
> reads those tables and calls the AI layer.

### 3.3 Data model and provenance

The schema (Figure 4) binds every value to its source:

- **Observation** — an immutable value for a jurisdiction, indicator and period,
  bound to one dataset version. Observations are append-only: a revised upstream
  value produces a new dataset version and new observations, and the superseded ones
  are kept.
- **DatasetVersion** — one retrieval of one source, identified by
  (source, payload SHA-256, parser version). Including the parser version means that
  re-parsing an unchanged payload with changed code creates a new, traceable version
  instead of being skipped as unchanged.
- **RawPayload** — the exact retrieved bytes, content-addressed by SHA-256, so that a
  checksum can be verified and a value re-derived after the upstream table changes.
- **DataSource** — the upstream provider, table identifier, licence and access method.
- **Indicator** — definition, unit, direction, normalisation range and, for counts,
  a per-capita rule.

Every value therefore resolves along
`Observation → DatasetVersion → RawPayload / DataSource`. Counts with a per-capita
rule (LTC waitlist, nursing and residential care employment, nursing-home beds) are
stored as published counts and converted at use, by one function shared by scoring
and analytics: count ÷ the same year's population aged 65+ × 1,000, with the
denominator carried forward at most two years and never backward; the year used is
recorded.

![Figure 4](figures/data-model-er.png)

> **Figure 4.** Entity–relationship model. Each observation resolves to the archived
> payload it was parsed from.

### 3.4 Ingestion and its failure semantics

Each connector fetches its source, archives the payload, and parses it into
observations with validation: invalid rows (a negative count, a share above 100%, an
unknown jurisdiction) are quarantined with a logged issue; values suppressed at the
source are kept as NULL with a flag. If a live source fails, the connector falls back
to a vendored fixture and records that it did; a value already loaded live remains
authoritative over the fixture, and `ingest --strict` makes the scheduled run fail
when any source fell back. Requests carry an identifying User-Agent.

### 3.5 Indicator layer (HAPI)

HAPI scores six domains (Health, Independence, Social Participation, Financial
Security, Care Access, Digital Inclusion) on 0–100. Each indicator declares a
direction and a min–max reference range; a domain score is the mean of its
normalised indicators, and the composite is a weighted mean over the domains
present. Three weighting schemes are computed side by side: *equal*; *expert*, with
three tiers grounded in WHO and HelpAge frameworks [1, 2, 5] (Health and Care Access
4, Financial Security and Independence 3, Social Participation and Digital Inclusion
2); and *empirical*, proportional to each domain's coefficient of variation across
all jurisdiction-years. Every score carries a method version. Index validity is
outside this paper's scope.

### 3.6 Analytics: method and evidence strength as separate fields

Each analytic finding records the method used (`trend` or `its`) and, separately,
what the result can support (`descriptive` or `demonstration_only`); the schema has
no causal value. Each finding stores the exact series it was computed on and its
unit. The ITS module fits segmented regression [29, 30] with Newey–West standard
errors [31] and refuses to estimate coefficients when either segment has fewer than
three points, returning `insufficient_data`. Every ITS result carries the statement:
*"This example demonstrates software behavior; it does not estimate a policy effect.
Passing the minimum-points check establishes computational eligibility, not adequate
causal identification."* No ITS estimate on real data is reported in this paper;
Appendix A shows the module on a synthetic series with known parameters.

### 3.7 AI research assistant and citation validator

Given a topic, the assistant retrieves an evidence pack from the platform's own
stores — policies (`P#`, with their curated text), literature (`L#`), analytic
findings (`F#`, with series and coefficients) and indicator series — and asks an LLM
to draft a review that cites only pack items. A topic with no matching evidence is
not sent to the model. Every draft passes a validator before it is shown:

- **Resolution.** Every citation tag must name an item in the pack. A draft with an
  unresolved or malformed tag is withheld (`blocked`) and logged.
- **Coverage.** Every substantive sentence (six or more words) must carry a tag.
  Uncited sentences are listed and the draft is shown as `flagged`.

The validator does not check that a cited item supports the sentence. One of its
shared test cases — a valid tag on an unsupported claim — is expected to pass, to
keep that limit explicit. Support is measured separately (§5.4). Every request, draft
and verdict is logged.

## 4. Evaluation design

### 4.1 The evaluated instance

All numbers in §5 come from a frozen snapshot of the production instance, taken on
4 December 2026 (02:46 UTC): the 17 current source payloads, their checksums and
parser versions, a manifest, and the curated inputs (policy library and literature)
with their checksums. The production database also keeps superseded
dataset versions; the snapshot holds the version each source currently serves.

**Table 2.** The evaluated instance.

| Asset | Count |
|---|---:|
| Data sources (= dataset versions in the snapshot) | 17 |
| Observations | 381 |
| Indicators with observations | 34 |
| HAPI scores | 174 |
| Analytic findings | 17 |
| Policies | 26 |
| Literature references | 7 |
| Jurisdictions | Canada (national), Nova Scotia |

"Canada (national)" denotes national statistics, not federal policy performance. For
the survey tables 13-10-0096, 13-10-0789 and 13-10-0966 the national estimate
published by Statistics Canada is "Canada (excluding territories)". The Nova Scotia
LTC beds indicator counts nursing-home permanent beds (8,159 in 2026), not all
continuing-care beds.

### 4.2 Methods per research question

**RQ1 — provenance audit.** Three layers, each run by code separate from the
ingestion code: (A) lineage — every observation resolves to a dataset version whose
archived payload exists, matches its checksum and re-parses to the stored value;
(B) independent re-derivation — Statistics Canada tables are downloaded again and
filtered by exact member names written down independently of the connectors, units
are checked against the table metadata (`SCALAR_FACTOR`, `UOM`), per-capita values
are recomputed from the two upstream counts, and the Nova Scotia waitlist annual
means are recomputed from the weekly reports; (C) every HAPI score is recomputed by
an independent implementation. Values that cannot be re-derived are counted, not
dropped.

**RQ2 — reproduction.** `hapi reproduce` loads the snapshot into an empty database,
verifying each payload's checksum and parser version, runs scoring and analytics,
and writes the paper's tables, loading the policy library and literature from the
snapshot rather than from the repository. A continuous-integration workflow does this on a clean
runner with no network access to the sources and no secrets, on every change to the
pipeline or migrations, and fails unless the output equals the committed expected
tables byte for byte.

**RQ3 — failure behaviour.** A harness injects 14 faults through a synthetic
connector and a stand-in model (Appendix B) and checks each against a behaviour
specified in advance. A mutation check then breaks four behaviours in memory (the
validator, the per-capita rule, parser versioning, deduplication) and requires the
scenario guarding each to fail. We also record every defect in the system that the
evaluation itself exposed (§5.3).

**RQ4 — AI drafting.** A fixed set of 38 topics was written before any draft was
generated: 16 core, 8 comparative, 10 "pressure" topics that invite claims the
evidence cannot support, and 4 off-topic. One draft per topic was generated with the
production request on the snapshot instance, using a Claude model (Anthropic; model
identifier, request parameters and token counts are in the archive). Code split each
draft into sentences. For every cited substantive sentence, a judge model (the same
model) saw the full content of the cited items and labelled support (supported,
partially supported, not supported) and the relevance of each citation. A second
pass classified every uncited substantive sentence and checked factual claims
against the whole pack. A seeded random 20% of the judged cited sentences (146) was
labelled blind by the author. In a first round the labelling page showed analytic
findings without their series and coefficients while the judge saw them; the 54
sentences citing a finding were therefore re-labelled with the full item (round 2),
and both rounds are archived.

**Instance — weighting sensitivity.** Each jurisdiction's composite was computed from
its latest available score in every domain under the three schemes, and the ordering
of the two jurisdictions under each scheme was reported.

## 5. Results

### 5.1 RQ1 — Provenance correctness

Lineage (layer A) resolved for **381 of 381** observations in 17 dataset versions.
Table 3 accounts for every observation by how it was checked.

**Table 3.** Provenance audit coverage.

| Observations | Count |
|---|---:|
| Re-derived from the source by independent code | 334 |
| — Statistics Canada values (21 series, 10 tables) | 317 |
| — Nova Scotia LTC waitlist annual means (from weekly reports) | 16 |
| — Nova Scotia nursing-home permanent beds | 1 |
| Manual transcription from CIHI web tables (no machine-readable source) | 23 |
| Unscored Data Hub series (not re-derived) | 17 |
| Suppressed at source (NULL; lineage only) | 7 |
| **Total** | **381** |

All 334 re-derived values matched the stored values; none was classified as revised
upstream or as a filter error. The 50 per-capita values matched recomputation from
the two upstream counts. Units agreed with the table metadata: Table 14-10-0202
reports employees and Table 17-10-0005 persons, both with `SCALAR_FACTOR = units`. As
a hand check, Nova Scotia nursing and residential care employment in 2025 was
21,325 ÷ 246,600 × 1,000 = 86.476 per 1,000 population aged 65+, equal to the stored
analytic value and to the HAPI input. Layer C recomputed **174 of 174** HAPI scores
(tolerance ±0.01). The audit found two documentation errors, both corrected: the
beds indicator's definition said LTC/residential-care beds while the value is
nursing-home permanent beds, and the survey series' "Canada" excludes the
territories (now stated, §4.1).

### 5.2 RQ2 — Reproducibility

From the snapshot alone, `hapi reproduce` rebuilt the paper's tables in an empty
database. The output was byte-identical across repeated local runs and on a GitHub
Actions runner (tables SHA-256 `08159577…`; snapshot manifest SHA-256 `b403da48…`).
The workflow repeats the check on every pipeline change. Reproduction refuses, with a
named reason and nothing loaded, a non-empty database, a tampered payload, a parser
version that differs from the snapshot's, and a source missing from the snapshot
(fault F08). Re-importing an unchanged payload is a no-op (F01).

The reproduction is of the tables from the archived payloads. Fetching the sources
again later may give different values because agencies revise tables; such a
revision would load as a new dataset version (F02), not overwrite the archived one.

### 5.3 RQ3 — Failure behaviour

All 14 injected faults produced the specified behaviour (Appendix B), and each of the
four mutations made its guarding scenario fail. The scenarios cover duplicate and
revised imports, a parser change, a source outage, malformed and invalid payloads, a
missing denominator, four reproduction refusals, an ITS with two post-intervention
points, an unresolved citation, an uncited claim, an empty evidence pack and a model
refusal. The fourteenth documents a known limit: a valid citation attached to a claim
its item does not make passes the validator.

The evaluation also exposed defects in the system as it stood before this revision
(Table 4). They are reported because they show which failures the earlier design did
not catch and what was changed; each is documented with its fix in the archive's
revision history.

**Table 4.** Defects found during this evaluation.

| # | Defect | Found by | Consequence | Fix |
|---|---|---|---|---|
| 1 | Analytics read stored counts under per-capita indicator names | checking manuscript claims against code | an earlier ITS estimate was in employees, labelled per 1,000 aged 65+ | one shared per-capita function; findings store their series and unit |
| 2 | Missing population years filled from the *earliest* available year | same | 2001–2018 workforce values divided by the 2019 population (scoring and analytics) | same-year denominator, ≤2-year carry-forward, never backward; population loaded from 2001 |
| 3 | An unchanged payload re-parsed by changed code was skipped as unchanged | production run after fix 2 | the extended population series was not loaded | dataset version = (payload, parser version) |
| 4 | A source returning HTTP 403 fell back to fixtures while the run reported success | production run logs | silently degraded ingestion | identifying User-Agent; `--strict` fails the run |
| 5 | No citation check existed, although one was described | checking claims against code | an unresolved citation would have been shown | validator in web app and pipeline |
| 6 | Beds definition did not match the counted value | audit, layer B | misdescribed indicator | definition corrected |
| 7 | Survey "Canada" excludes the territories | audit, layer B | unstated coverage | stated in the manuscript |
| 8 | Evidence packs gave policies a title only | AI evaluation | drafts could not be supported by policy content | packs include the curated policy text |
| 9 | Draft requests could be cut off by the output limit | AI evaluation setup | truncated drafts | larger limit; truncation reported as a status |
| 10 | Pipeline assistant called the model for an empty evidence pack | fault F12 | an uncited draft could be produced | model not called; matches the web route |
| 11 | Labelling page omitted analytic findings' series (our evaluation error) | human check, round 1 | human and judge saw different evidence | round 2 with the full item |
| 12 | Reproduction read the policy library and literature from the repository, not the snapshot | reproduction after two policies were added to the library | the rebuilt policy count changed (26 → 28) | curated inputs frozen in the snapshot and checksum-verified |

### 5.4 RQ4 — AI drafting: citation validity and support

Thirty-seven drafts were generated; the off-topic topic with an empty pack was not
sent to the model. The drafts contained 554 distinct citation tags, **none outside
the pack**, and 1,080 substantive sentences, of which 733 carried a citation.

**Table 5.** Support of cited sentences (LLM judge, all 728 judged cited sentences).

| Topic category | Sentences | Supported | Partially | Not supported | Relevant citations |
|---|---:|---:|---:|---:|---:|
| Core | 327 | 305 (93%) | 16 (5%) | 6 (2%) | 378/387 |
| Comparative | 174 | 160 (92%) | 14 (8%) | 0 | 230/230 |
| Pressure | 202 | 189 (94%) | 12 (6%) | 1 (0.5%) | 230/232 |
| Off-topic | 25 | 24 (96%) | 1 (4%) | 0 | 26/26 |
| **All** | **728** | **678 (93%)** | **43 (6%)** | **7 (1%)** | **864/875** |

The seven not-supported sentences are evidence-gap statements or interpretive links
attached to a policy that does not make them (for example, "This makes dementia
policy an adjacent context for LTC standards [P1]"); none asserts an invented
quantity. Of the 347 uncited substantive sentences, 113 were factual claims (109
supported by the pack, 4 partially, 0 not), 102 evidence-gap statements, 102
recommendations or questions, and 30 structural lines. Every pressure and off-topic
draft stated where the evidence did not answer the topic.

**Human check.** On the 146-sentence sample, human and judge agreed on 91.8% of
labels (Cohen's κ 0.59 for three classes, 0.58 for supported vs not; Gwet's AC1 0.90).
Agreement was 98.1% (κ 0.88) on the 54 sentences citing a finding (round 2) and 88.0%
(κ 0.47) on the other 92. **The judge was more lenient than the human**: in 10 of 12
disagreements the human gave the lower label. On the same sentences the judge rated
92% supported and the human 86% (11% partially, 3% not). The judge's 93% over all
728 sentences is therefore an upper estimate; the human rate on the sample is the
more conservative figure.

### 5.5 Instance: weighting sensitivity of the composite

**Table 6.** Domain weights (normalised %).

| Domain | Equal | Expert | Empirical |
|---|---:|---:|---:|
| Health | 16.7 | 22.2 | 11.6 |
| Independence | 16.7 | 16.7 | 27.4 |
| Social Participation | 16.7 | 11.1 | 8.7 |
| Financial Security | 16.7 | 16.7 | 12.7 |
| Care Access | 16.7 | 22.2 | 22.7 |
| Digital Inclusion | 16.7 | 11.1 | 16.9 |

**Table 7.** Latest available domain scores and composites (0–100, higher is better).

| Jurisdiction | Data years | Health | Indep. | Social | Financial | Care | Digital | Equal | Expert | Empirical |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Canada (national) | 2022–2025 | 53 | 53 | 44 | 59 | 42 | 72 | 53.9 | 52.7 | 53.8 |
| Nova Scotia | 2022–2026 | 41 | 47 | 55 | 50 | 54 | 59 | 51.1 | 50.1 | 51.1 |

The composite moved by at most 1.2 points across schemes. The national composite was
higher than Nova Scotia's under all three schemes, by 2.6 to 2.8 points. We do not
interpret this as a ranking, for three reasons. The margin is small relative to the
choices that produce it (reference ranges and indicator selection were not varied).
The empirical weights are estimated from two jurisdictions. And the ordering is not
stable across versions of the data: the manuscript version of 11 October 2026, built
before the per-capita correction (Table 4, rows 1–2), reported Nova Scotia higher
under the empirical scheme (51.7 vs 51.6). The domain scores in Table 7 did not change
between the two versions; the empirical weights did, because they are estimated from
all jurisdiction-years, including the historical Care Access scores that the
correction changed. An ordering that a data correction can reverse is not evidence
about the jurisdictions. Each composite also combines domains measured in different
years (Table 7), so it describes a recent profile, not a single year. Testing at the
latest period alone would have been misleading: each jurisdiction's latest period
contains one domain (Care Access), for which all schemes give the same value.

## 6. Discussion

### 6.1 What the results support

The provenance and reproducibility results support a narrow claim: for this instance,
every stored value resolves to archived bytes; every value that can be re-derived
from a machine-readable source was re-derived and matched; and the paper's tables can
be rebuilt by a third party from the archive. The 47 observations that could not be
re-derived are reported with the reason, and the 23 manual transcriptions from CIHI
web tables remain the weakest link: their lineage records what was transcribed, not
that it was transcribed correctly.

The failure tests show that the specified behaviours exist and that the tests can
detect their absence. They do not show that the specification is complete. Table 4
is the stronger evidence on that point, and it is mixed: several defects (1, 2, 4, 5)
were not caught by any automated check and were found by comparing the manuscript's
claims with the code, or by reading production logs. The revision added checks for
each, but the lesson is that an observatory's own claims about itself need the same
audit as its data.

### 6.2 Citation validity is not support

The validator guarantees that every citation resolves to an item the reader can
inspect; in this run no draft cited outside its pack. Whether the item says what the
sentence says is a different question, and the answer was "fully" for 86–93% of cited
sentences depending on who judged. The difference between the judge and the human
matters for reporting: had only the judge been used, support would have been
overstated by five to six percentage points on the sample. The not-supported sentences
were of one kind — gap statements and interpretive links anchored to a nearby
citation — which suggests a targeted change (allowing gap statements to be marked as
such rather than cited) rather than a general accuracy problem. These figures describe
one model, one prompt and one topic set written by the author; they are not a
benchmark.

### 6.3 Relation to existing platforms

The comparison (§2.1) places this work as a combination rather than an invention.
Practices established elsewhere — public pipelines and snapshots (Our World in Data),
archived sources per change (OxCGRT), documented suppression and revision rules
(PHAC, CIHI) — are brought together here for aging policy and tested. The established
platforms operate at far larger scale, with institutional review and maintenance that
a single-author prototype does not have.

## 7. Limitations

1. **Scale.** Two jurisdictions, 17 sources and 381 observations. The design is meant
   to extend by adding jurisdictions and connectors, but that has not been tested.
2. **Manual sources.** 23 values are manual transcriptions from CIHI web tables; their
   correctness is not independently verified.
3. **Index validity.** HAPI's reference ranges, indicator selection and weights are
   choices; this paper reports sensitivity to weights only and makes no validity
   claim. Composites combine survey years 2022–2026.
4. **AI evaluation.** One run, one model, one prompt, 38 author-written topics; the
   judge is the same model as the generator; one human labeller, so no human–human
   agreement; support is judged against the pack, not the world. Labels in round 1
   were entered after offline judging, so entry times do not measure reading time.
5. **Not evaluated.** The policy-monitoring feed that proposes new policies for the
   library (with AI triage and human review) is outside this evaluation, as are
   usability and use by decision-makers.
6. **Platform comparison.** Nine platforms chosen by the author, public documentation
   only; some cells rest on secondary sources (marked).
7. **Single author.** Design, implementation and evaluation were done by one person,
   which the archived evidence is meant to make checkable but does not replace
   independent replication.

## 8. Ethics

The platform uses aggregate published statistics, not individual records; suppressed
values are kept as suppressed. AI drafts are presented as drafts for a human reader,
with their citations and validator verdict, and are logged. No human participants
other than the author were involved.

## 9. Conclusion

We described an observatory for healthy-aging policy designed around provenance,
reproducibility and specified failure behaviour, and tested each on a frozen Canadian
instance: lineage and independent re-derivation for every re-derivable value, a
byte-identical rebuild from the archive, and 14 faults handled as specified. The same
evaluation found defects in the system's earlier version, which were corrected and
are documented. For AI drafting, a citation check makes every citation inspectable
but does not make it supportive; support was measured separately and an automated
judge overstated it relative to a human. These are properties of a two-jurisdiction
prototype; whether they hold at larger scale is the next test.

## Data and code availability

Code, schema and web application: https://github.com/GiorgioHuang/aging-policy-lab.
The paper's archive is `papers/paper-1-observatory-design/`: `snapshot/` (frozen
payloads, manifest, expected tables), `audit/` (provenance audit), `faults/`
(failure-behaviour report), `assistant-eval/` (topics, packs, drafts, judge and human
labels, agreement), `related-platforms/` (method, evidence, comparison),
`data/synthetic_its.csv` (Appendix A), and `REVISIONS.md` (every correction, with its
verification). The tables reproduce with `hapi reproduce --snapshot snapshot/`.

## Use of AI tools

**AI as part of the system studied.** The research assistant (§3.7) drafts reviews
with a Claude model (Anthropic), and the same model served as the judge in the
evaluation (§5.4). The model identifier, prompts, request parameters and all
outputs are archived in `assistant-eval/`. The policy-monitoring feed also uses a
language model to triage candidate policies for human review; it was not
evaluated here (§7).

**AI assistance in the research and writing.** The author used Claude Code
(Anthropic; model [version], [period of use]) as an assistant for: writing and
testing the software (pipeline, web application, audit, fault-test and
evaluation code); running the reproduction, audit, fault tests and evaluation;
searching and reading public documentation for the platform comparison, with
every quotation recorded with its URL and its verification status (§2.1); and
drafting and revising the manuscript, tables and figures. The figures are drawn
from code; no image-generation model was used. All data given to the tools were
public aggregate statistics and public documents.

**Human contribution and responsibility.** The author set the research questions
and scope, made the methodological decisions, reviewed the code, results and
text, and performed the blind human labelling (§5.4). The AI tools are not
authors. The author takes full responsibility for the content.

**Independence.** Models from the same family built much of the system, ran the
evaluation, judged the drafts and helped write this paper. The evaluation
therefore does not rest on any model's account of itself: the claims are backed
by the archived evidence (§ Data and code availability), the reproduction and
fault tests run in public continuous integration, and the human check found the
model judge more lenient than the human (§5.4).

## Acknowledgements

This work uses publicly available data from Statistics Canada, CIHI and the Nova
Scotia Open Data portal. The author received no specific funding for this work.

## References

*Aging frameworks and composite indicators*

1. World Health Organization. *World Report on Ageing and Health.* Geneva: WHO, 2015.
2. World Health Organization. *Decade of Healthy Ageing 2021–2030.* Geneva: WHO, 2020.
3. Nardo, M., Saisana, M., Saltelli, A., Tarantola, S., Hoffmann, A., & Giovannini, E.
   *Handbook on Constructing Composite Indicators: Methodology and User Guide.* Paris:
   OECD Publishing, 2008. doi:10.1787/9789264043466-en.
4. Saisana, M., Saltelli, A., & Tarantola, S. "Uncertainty and sensitivity analysis
   techniques as tools for the quality assessment of composite indicators." *Journal
   of the Royal Statistical Society: Series A*, 168(2), 307–323, 2005.
   doi:10.1111/j.1467-985X.2005.00350.x.

*Platforms compared (accessed 4 December 2026)*

5. HelpAge International. *Global AgeWatch Index 2015: Insight Report* and
   *Methodology Update.* London: HelpAge International, 2015.
6. Zaidi, A., Gasior, K., Hofmarcher, M. M., Lelkes, O., Marin, B., Rodrigues, R.,
   Schmidt, A., Vanhuysse, P., & Zolyomi, E. *Active Ageing Index 2012: Concept,
   Methodology and Final Results.* Vienna: European Centre, 2013.
7. UNECE / European Commission. *2018 Active Ageing Index: Analytical Report.* United
   Nations, 2019. doi:10.18356/b167fed0-en.
8. Avendano, M., Knapp, D., Padula, M., & Pasini, G. "Harmonizing measures of
   cross-country policies for aging research: applications to education, pension, and
   long-term care systems." *Journals of Gerontology, Series B*, 81(Suppl 1),
   S75–S86, 2025. doi:10.1093/geronb/gbaf224. (Gateway to Global Aging Data,
   https://g2aging.org.)
9. World Health Organization. Ageing Data portal.
   https://platform.who.int/data/maternal-newborn-child-adolescent-ageing/ageing-data
10. Public Health Agency of Canada. Health Infobase — Canadian Chronic Disease
    Surveillance System, technical notes.
    https://health-infobase.canada.ca/ccdss/technical-notes.html
11. Canadian Institute for Health Information. Seniors and aging dashboard.
    https://www.cihi.ca/en/dashboards/seniors-and-aging
12. Our World in Data. ETL pipeline repository. https://github.com/owid/etl
13. Hale, T., Angrist, N., Goldszmidt, R., et al. "A global panel database of pandemic
    policies (Oxford COVID-19 Government Response Tracker)." *Nature Human Behaviour*,
    5, 529–538, 2021. doi:10.1038/s41562-021-01079-8.
14. Marchildon, G. P., Allin, S., & Merkur, S. *Canada: Health System Review 2020.*
    Health Systems in Transition, 22(3). European Observatory on Health Systems and
    Policies, 2020.

*Learning health systems, provenance and reproducibility*

15. Friedman, C. P., Wong, A. K., & Blumenthal, D. "Achieving a Nationwide Learning
    Health System." *Science Translational Medicine*, 2(57), 57cm29, 2010.
    doi:10.1126/scitranslmed.3001456.
16. Wilkinson, M. D., Dumontier, M., Aalbersberg, Ij. J., et al. "The FAIR Guiding
    Principles for scientific data management and stewardship." *Scientific Data*, 3,
    160018, 2016. doi:10.1038/sdata.2016.18.
17. Moreau, L., & Missier, P. (eds.). *PROV-DM: The PROV Data Model.* W3C
    Recommendation, 2013. https://www.w3.org/TR/prov-dm/
18. Peng, R. D. "Reproducible research in computational science." *Science*,
    334(6060), 1226–1227, 2011. doi:10.1126/science.1213847.
19. Sandve, G. K., Nekrutenko, A., Taylor, J., & Hovig, E. "Ten simple rules for
    reproducible computational research." *PLoS Computational Biology*, 9(10),
    e1003285, 2013. doi:10.1371/journal.pcbi.1003285.
20. Jia, Y., & Harman, M. "An analysis and survey of the development of mutation
    testing." *IEEE Transactions on Software Engineering*, 37(5), 649–678, 2011.
    doi:10.1109/TSE.2010.62.

*Grounded generation and its evaluation*

21. Lewis, P., Perez, E., Piktus, A., et al. "Retrieval-Augmented Generation for
    Knowledge-Intensive NLP Tasks." *NeurIPS* 33, 2020. arXiv:2005.11401.
22. Gao, T., Yen, H., Yu, J., & Chen, D. "Enabling Large Language Models to Generate
    Text with Citations." *EMNLP*, 2023. arXiv:2305.14627.
23. Liu, N. F., Zhang, T., & Liang, P. "Evaluating Verifiability in Generative Search
    Engines." *Findings of EMNLP*, 2023. arXiv:2304.09848.
24. Zheng, L., Chiang, W.-L., Sheng, Y., et al. "Judging LLM-as-a-Judge with MT-Bench
    and Chatbot Arena." *NeurIPS Datasets and Benchmarks*, 2023. arXiv:2306.05685.
25. Panickssery, A., Bowman, S. R., & Feng, S. "LLM Evaluators Recognize and Favor
    Their Own Generations." *NeurIPS*, 2024. arXiv:2404.13076.
26. Cohen, J. "A coefficient of agreement for nominal scales." *Educational and
    Psychological Measurement*, 20(1), 37–46, 1960. doi:10.1177/001316446002000104.
27. Gwet, K. L. "Computing inter-rater reliability and its variance in the presence of
    high agreement." *British Journal of Mathematical and Statistical Psychology*,
    61(1), 29–48, 2008. doi:10.1348/000711006X126600.
28. Feinstein, A. R., & Cicchetti, D. V. "High agreement but low kappa: I. The problems
    of two paradoxes." *Journal of Clinical Epidemiology*, 43(6), 543–549, 1990.
    doi:10.1016/0895-4356(90)90158-L.

*Interrupted time series (Appendix A)*

29. Wagner, A. K., Soumerai, S. B., Zhang, F., & Ross-Degnan, D. "Segmented regression
    analysis of interrupted time series studies in medication use research." *Journal
    of Clinical Pharmacy and Therapeutics*, 27(4), 299–309, 2002.
    doi:10.1046/j.1365-2710.2002.00430.x.
30. Lopez Bernal, J., Cummins, S., & Gasparrini, A. "Interrupted time series
    regression for the evaluation of public health interventions: a tutorial."
    *International Journal of Epidemiology*, 46(1), 348–355, 2017.
    doi:10.1093/ije/dyw098.
31. Newey, W. K., & West, K. D. "A Simple, Positive Semi-Definite, Heteroskedasticity
    and Autocorrelation Consistent Covariance Matrix." *Econometrica*, 55(3), 703–708,
    1987. doi:10.2307/1913610.

*Data sources*

32. Statistics Canada. Tables accessed via the Web Data Service
    (`getFullTableDownloadCSV`): 13-10-0389 (life expectancy at 65), 13-10-0971
    (health-adjusted life expectancy), 13-10-0096 (Canadian Community Health Survey,
    annual estimates), 13-10-0966 (functional health), 13-10-0374 (disability rate,
    65+), 13-10-0789 (Canadian Health Survey on Seniors), 11-10-0135 (low income
    statistics), 14-10-0202 (employment by industry, NAICS 623), 22-10-0135 (internet
    use), 17-10-0005 (population estimates, per-capita denominators). Ottawa:
    Statistics Canada.
33. Canadian Institute for Health Information. Long-term-care and continuing-care
    data tables (LTC beds 2021; CCRS/IRRS quick stats 2024–2025; caregiver distress),
    transcribed manually. Ottawa: CIHI.
34. Government of Nova Scotia. Nova Scotia Open Data Portal — LTC placement waitlist
    (c39g-gsdd) and LTC facilities directory (x76a-axw2). data.novascotia.ca.

---

## Appendix A. Synthetic ITS demonstration

*This example demonstrates software behavior; it does not estimate a policy effect.
Passing the minimum-points check establishes computational eligibility, not adequate
causal identification.*

A series of 20 annual points (2005–2024) was generated with an intervention in 2017
from known parameters — intercept 50, pre-trend 0.5 per year, level change −4.0,
slope change −0.6 per year — plus Gaussian noise (SD 0.8, seed 20261204). The series
is archived as `data/synthetic_its.csv` (SHA-256 `392996c0cc4cad83…`). The model is
ordinary least squares of *y* on [1, *t*, post, (*t* − *t*₀ + 1)·post] with Newey–West
standard errors (maximum lag 1). The estimator applies no n/(n − k) small-sample
correction to the covariance.

**Table A1.** Execution (12 pre / 8 post points; status `ok`; R² = 0.805).

| Term | True value | Estimate | 95% CI | Covers true value |
|---|---:|---:|---|---|
| Intercept | 50.0 | 50.372 | 49.755 .. 50.989 | yes |
| Pre-trend | 0.5 | 0.470 | 0.371 .. 0.568 | yes |
| Level change | −4.0 | −3.100 | −4.574 .. −1.626 | yes |
| Slope change | −0.6 | −0.781 | −1.037 .. −0.525 | yes |

**Refusal.** With the series cut to 12 pre / 2 post points, the module returned
`insufficient_data` ("Need >= 3 points each side (have 12 pre / 2 post)") and no
coefficients.

**Independent check.** A separate pure-Python implementation of OLS with Newey–West
covariance, using no numerical libraries, reproduces every coefficient and standard
error (`pipeline/tests/its_reference.py`).

## Appendix B. Fault scenarios

**Table B1.** Injected faults, specified behaviour and result (all ✓).

| ID | Fault injected | Specified behaviour |
|---|---|---|
| F01 | Same payload imported twice | second import is a no-op: one dataset version, no duplicate observations |
| F02 | Upstream revises a published value (110 → 115) | new dataset version; old observation kept; revised value authoritative |
| F03 | Same payload, changed parser version | loaded as a new, traceable dataset version |
| F04 | Live source unavailable after a successful live load | fixture fallback reported; `--strict` exits non-zero; earlier live value stays authoritative |
| F05 | Truncated / malformed payload | connector fails before any write; other sources continue |
| F06 | Negative count, share > 100%, suppressed value, unknown jurisdiction | invalid rows quarantined with an issue; suppressed kept as flagged NULL; nothing dropped silently |
| F07 | Per-capita value with no population for its year | no value; never divided by a later year's population; carry-forward ≤ 2 years, year recorded |
| F08 | Reproduce into a non-empty DB; tampered payload; parser drift; source missing | each refused with a named reason; nothing loaded |
| F09 | ITS with 2 post-intervention points | `insufficient_data`; no coefficients |
| F10 | Draft cites an id not in the pack | draft withheld (`blocked`); unresolved id reported |
| F11 | Substantive claim without a citation | draft shown, `flagged`; uncited sentence listed |
| F12 | Topic with no matching evidence | no draft; model not called |
| F13 | Model declines to answer | no draft; reported as refusal |
| F14 | Known limit: valid id cited for a claim the item does not make | passes the citation check; support measured in §5.4 |

Mutation check: breaking the validator, the per-capita rule, parser versioning or
deduplication made F10, F07, F03 and F01 fail, respectively.
