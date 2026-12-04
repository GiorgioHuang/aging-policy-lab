# Paper 1 — A Provenance-Aware Healthy Aging Policy Observatory

*System Design and Technical Evaluation Using Canadian Public Data.*
Manuscript: [`paper.md`](paper.md); built LaTeX and PDF: [`build/`](build).

**Claim.** Provenance, reproducibility and failure behaviour can be specified and
tested as properties of a policy observatory; a citation that resolves is not a
citation that supports. The paper evaluates the system, reports no policy effect,
and makes no validity claim for the composite index. Its conclusions rest only on
the evidence archived here.

**Research questions.** RQ1 provenance correctness · RQ2 reproducibility ·
RQ3 failure behaviour · RQ4 AI drafting (citation validity vs support). The
composite's weighting sensitivity is reported as an instance.

## Evidence archive

| Directory | What it holds | Paper section |
|---|---|---|
| `snapshot/` (PR #13) | frozen payloads, manifest, expected tables | §4.1, §5.2 |
| [`audit/`](audit) | provenance audit, layers A–C | §5.1 |
| [`faults/`](faults) | 14 fault scenarios + mutation check | §5.3, App. B |
| [`assistant-eval/`](assistant-eval) | topics, packs, drafts, judge and human labels | §5.4 |
| [`related-platforms/`](related-platforms) | method, evidence, comparison of 9 platforms | §2.1 |
| [`data/synthetic_its.csv`](data/synthetic_its.csv) | synthetic ITS series | App. A |
| [`REVISIONS.md`](REVISIONS.md) | every correction, with its verification | §5.3 (Table 4) |

## Reproducing the tables

From the frozen snapshot, in an empty database (what CI runs in
`.github/workflows/reproduce.yml`):

```bash
bash db/migrate.sh --seed
cd pipeline
python -m hapi_pipeline.cli reproduce \
  --snapshot ../papers/paper-1-observatory-design/snapshot --out /tmp/out
diff ../papers/paper-1-observatory-design/snapshot/expected/paper-tables.md /tmp/out/paper-tables.md
```

Audit and fault tests: `hapi audit` and `hapi fault-tests` (workflows
`provenance-audit.yml`, `fault-tests.yml`).

## Building the PDF

```bash
bash build.sh   # -> build/paper.tex, build/paper.pdf (needs pandoc + xelatex)
```

`build.sh` also copies the PDF and Figure 1 to `apps/web/public/papers`. Figures
regenerate from `figures/` (see its README).

## Open items before submission

- Author list, affiliation and funding statement.
- AI-use statement wording (§ "Use of AI tools") against the target venue's policy.
- Two platform-comparison cells rest on secondary sources (Active Ageing Index
  methodology; Global AgeWatch Insights); verify if the primary documents become
  retrievable.
