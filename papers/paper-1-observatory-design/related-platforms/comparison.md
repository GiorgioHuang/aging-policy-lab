# Related-platform comparison — results

Method: `README.md`. Evidence and verification status per cell: `evidence.md`.
"n.d." = not documented in the places searched (not the same as absent).
D1 levels: 1 report/dataset citation · 2 indicator-level source · 3 value-level lineage.

| Platform | Aging-specific | Canada level | Content | Status | D1 provenance | D2 code public / inputs versioned / rebuild documented | D3 revisions & failure handling (documented) | D4 index: weights / weighting sensitivity / rank robustness | D5 AI-generated text |
|---|---|---|---|---|---|---|---|---|---|
| Global AgeWatch Index | yes | national | outcomes | ranking last 2015 | 2 (sources and access dates per indicator) | n.d. / n.d. / n.d. | countries without comparable data excluded; missing indicators noted | HDI-style method published / n.d. by producer / n.d. | none found |
| Active Ageing Index | yes | none found | outcomes | last round 2018 data* | 2* | n.d. / n.d. / n.d. | n.d. | published* / third-party only* / third-party only* | none found |
| Gateway to Global Aging Data | yes | none found | policies + harmonized survey data | active; "under review" notice | 2 (primary legal sources "in most cases"; DOI per policy document; lettered dataset versions) | n.d. / versioned outputs / n.d. | non-comparability documented per variable | n/a | none found |
| WHO Ageing Data portal | yes | national | outcomes + policy monitoring | active | 2 (indicator metadata) | n.d. / n.d. (API values) / n.d. | comparability breaks noted per indicator | n/a | none found |
| PHAC Health Infobase (aging products) | partly | national, provincial | outcomes | active (Nov 2026) | 2 (source and data year per figure) | n.d. / n.d. (data package with dates) / no (aggregate inputs) | annual re-extraction may change past estimates; small-count suppression; CV rules | n/a | machine-readable view, no generated text |
| CIHI Seniors and aging | yes | national to facility | outcomes / performance | active (Nov 2026) | 2, plus per-data-point notes | n.d. / n.d. / no (record-level inputs restricted) | method changes and suppression noted; dated enhancements page | n/a (top-10% flags) | none public |
| Our World in Data | no | national | outcomes | active | 3 at snapshot-file level (own snapshots, `source_checksum`) | yes / yes (dated snapshots; some private; auto-updates overwrite) / yes | change detection, chart-diff review before merge, anomaly tool | n/a | internal staff tooling only |
| OxCGRT | no (COVID; elderly-protection indicator) | national + 13 provinces/territories | policies | final 2023 | per-change source note with web-archived page | no (index code n.d.) / git history / n.d. | rule when indicators missing (no value returned); retrospective recoding logged | equal weights, formula published / robustness in working paper* / n.d. | none found |
| European Observatory (HiT, HSPM) | no | national (provinces in prose) | policies (narrative) | active (Canada HiT 2020) | 1 | no / no / no | new editions, dated updates | n/a | none found |
| **This observatory** | yes | national + Nova Scotia | policies + outcomes | prototype, active | 3 per value (payload SHA-256, parser version, archived bytes) | yes / yes (frozen snapshot) / yes (CI rebuilds tables byte-identically) | 14 injected faults tested; revisions create new versions; refusal when data insufficient; loud fallback | 2 schemes published / yes / reported **not** robust | cited drafts; validator; judge + human evaluation |

\* Not verified against the primary document (host not reachable); see `evidence.md`.

## What the comparison supports

1. **No single property is new.** OWID has open code, its own source snapshots
   and checksums at a larger scale and maturity; OxCGRT archived the source page
   for every coding change; PHAC and CIHI document revisions and suppression
   more fully than this prototype (which reuses published aggregates and has no
   suppression rules of its own); GAWI and AAI published their weighting.
2. **What we did not find elsewhere** among these nine: value-level lineage to
   an archived source payload, a documented third-party rebuild, published
   weighting sensitivity with a stated rank verdict, and an evaluated
   AI-drafting layer, *combined* in one aging-policy platform covering Canada.
   The aging-specific platforms reviewed document provenance at indicator level
   at best and publish no processing code.
3. **AI drafting is rare and unevaluated where present.** No public platform
   reviewed generates text for users; LLM use appears in internal tooling (OWID)
   and in an unreleased prototype (PHAC). None publishes a citation check or an
   evaluation of generated text.
4. **Limits of this comparison.** Nine platforms, chosen by us; public
   documentation only (a platform may do more internally); one reviewer team;
   some cells unverified (marked). The observatory is a prototype with two
   jurisdictions and one maintainer, which the established platforms are not.
