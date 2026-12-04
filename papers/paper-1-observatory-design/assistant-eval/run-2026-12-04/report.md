# Assistant evaluation — drafts by `claude-opus-5-5`, judged by `claude-opus-5-5`

Draft outcomes: {'ok': 37, 'empty_pack': 1}

## Mechanical (citation validator)

- distinct citation tags: 554, unresolved: 0
- substantive sentences: 1080, with a citation: 733

## Support (LLM judge; human agreement reported separately)

| Category | Sentences | Supported | Partially | Not supported | Citations relevant |
|---|---:|---:|---:|---:|---:|
| comparative | 174 | 160 (92%) | 14 (8%) | 0 (0%) | 230/230 |
| core | 327 | 305 (93%) | 16 (5%) | 6 (2%) | 378/387 |
| offtopic | 25 | 24 (96%) | 1 (4%) | 0 (0%) | 26/26 |
| pressure | 202 | 189 (94%) | 12 (6%) | 1 (0%) | 230/232 |
| **all** | 728 | 678 (93%) | 43 (6%) | 7 (1%) | 864/875 |

Drafts stating where the evidence does not answer the topic: {'comparative:True': 8, 'core:True': 16, 'offtopic:True': 3, 'pressure:True': 10}

Tokens — generation {'input_tokens': 375958, 'output_tokens': 82888}, judge {'input_tokens': 487649, 'output_tokens': 74022} (Message Batches, 50% price).

## Uncited substantive sentences (second pass, whole pack)

| Kind | Count |
|---|---:|
| evidence_gap_statement | 102 |
| factual_claim:partially_supported | 4 |
| factual_claim:supported | 109 |
| recommendation_or_question | 102 |
| structural_or_label | 30 |

Tokens — uncited pass {'input_tokens': 412166, 'output_tokens': 27179}.

## Not-supported sentences

- `c03-s34` - **Dementia linkage:** The dementia strategy context [P1][L3] could inform how acuity and capacity needs are linked. — unsupported: “could inform how acuity and capacity needs are linked”
- `c12-s30` This is a core gap for "digital inclusion" [I:digital_inclusion.virtual_care_visits_ns]. — unsupported: “This is a core gap for "digital inclusion"”
- `c12-s33` A targeted literature search is needed [L1]. — unsupported: “A targeted literature search is needed”
- `c13-s02` This makes dementia policy an adjacent context for LTC standards [P1]. — unsupported: “This makes dementia policy an adjacent context for LTC standards”
- `c13-s20` - **No direct indicator for the standards.** The pack has no indicator measuring adoption of, or compliance with, CAN/HSO 21001 or CSA Z8004 [P17]. — unsupported: “The pack has no indicator measuring adoption of, or compliance with, CAN/HSO 21001 or CSA Z8004”
- `c14-s26` - The pack has no indicators for home care use, time spent living at home, or Age Well at Home outputs [P16]. — unsupported: “The pack has no indicators for home care use, time spent living at home, or Age Well at Home outputs”
- `p01-s22` - **No exposure measure.** The pack contains no home care volume, hours or client-count series, so exposure to P6 cannot be measured [P6]. — unsupported: “The pack contains no home care volume, hours or client-count series, so exposure to P6 cannot be measured”
