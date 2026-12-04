# Assistant evaluation

Does a cited draft say only what its evidence says? Run on the frozen snapshot
instance (PR #13) with the fixed topic set in `topics.json` (frozen before any
draft was generated): 16 core, 8 comparative, 10 pressure (inviting claims the
evidence cannot support) and 4 off-topic topics.

`run-2026-12-04/` — `results.json` (drafts, validator reports, judge labels),
`packs.json` (the exact evidence each draft was written from), `report.md`,
`human_sample.csv` (blind sample). Workflow runs 47279526235 (generation +
judge, commit `3142bac`) and 47280287303 (uncited-sentence pass, `d6c075b`).
Drafts and judge: `claude-opus-5-5`, via Message Batches; drafts use the
production request (`ai.assistant.draft_request`). Cost about US$4.40.

## Method

1. Generate one draft per topic; a topic with an empty pack is not sent.
2. Mechanical check (citation validator): every tag resolves to a pack item.
3. Code splits each draft into sentences. For every cited substantive sentence,
   the judge sees the full content of the items it cites and labels support
   (supported / partially / not), relevance of each citation, and whether the
   draft states where the evidence does not answer the topic.
4. Second pass: every uncited substantive sentence is classified (factual claim,
   evidence-gap statement, recommendation/question, structural) and factual
   claims are checked against the whole pack.
5. Human check: a seeded 20% of judged cited sentences (146), labelled blind.

## Results (LLM judge; human check below)

- 37 drafts generated, 1 empty pack (model not called); 0 unresolved tags.
- 1,080 substantive sentences: 733 cited, 347 uncited.
- Cited (728 judged): 93% supported, 6% partially, 1% not (7); 864/875
  citations relevant.
- Uncited: 113 factual claims (109 supported, 4 partially, 0 not), 102
  evidence-gap statements, 102 recommendations/questions, 30 structural lines.
- The 7 not-supported sentences are all evidence-gap statements or interpretive
  links attached to a policy that does not say them; none asserts an invented
  fact. Every pressure and off-topic draft stated where the evidence does not
  answer the topic.

## Human check

Round 1 (2026-12-04, 146 sentences, `human_labels_round1.csv`,
`agreement-round1-all.json`): raw agreement 0.83, Cohen's kappa 0.36 (3-class) /
0.34 (supported vs not). The labeller judged the sentences outside the labelling
page first and entered the decisions there afterwards, so entry times are not
reading times.

**Error in round 1 (ours):** the labelling page cut each analytic finding (F#)
to a short summary, without its annual series or model coefficients, while the
judge saw the full item. For the 54 sentences that cite a finding, human and
judge therefore judged different evidence (agreement 0.74, kappa 0.22); most
disagreements are values only the full item shows (a peak year, a coefficient,
R²). On the 92 sentences where both saw the same evidence: agreement 0.88,
kappa 0.47. Round 2 re-labels the 54 finding sentences with the full item.

Round 2 and final (`human_labels.csv`, `agreement.json`): with the full item
shown, 13 of the 54 labels changed (12 towards supported). Final set = round 1
for the 92 sentences without a finding + round 2 for the 54 with one:

| Subset | n | Raw agreement | Cohen's kappa (3-class) | kappa (binary) |
|---|---:|---:|---:|---:|
| All | 146 | 0.918 | 0.589 | 0.582 |
| Cite a finding (round 2) | 54 | 0.981 | 0.879 | 0.879 |
| Other (round 1) | 92 | 0.880 | 0.473 | 0.461 |

Gwet's AC1 (binary, robust to the skew towards "supported"): 0.898.
**The judge is more lenient than the human**: of 12 disagreements, the human was
stricter in 10. On the same 146 sentences the judge labels 92% supported, the
human 86% (11% partially, 3% not). The judge's 93% on all 728 cited sentences
should therefore be read as an upper estimate, reported beside the human rate.

## Limits

- The judge is the same model as the generator, and the human check finds it
  more lenient (above). One human labeller; no human-human agreement.
- Support is judged against the pack, not against the world: a claim the pack
  supports can still be wrong if the pack is.
- One run, one model, one prompt, 38 topics written by the authors; not a
  benchmark of the model.
