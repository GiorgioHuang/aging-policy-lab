# Evidence (accessed 2026-12-04)

Status of each quote: **V** = verbatim, checked by us against the fetched page,
PDF or repository; **A** = verbatim per a research agent that fetched the page,
not re-checked by us; **U** = from search-engine extracts or secondary sources,
not verified against the primary page (stated as such wherever used).
Not reachable: globalagewatchindex.helpage.org (TLS certificate does not match
the host), unece.org / statswiki.unece.org / un-ilibrary.org /
link.springer.com (automated-access challenge; not bypassed).

## HelpAge Global AgeWatch Index (GAWI)
- Coverage and scope. V: "comparable data, it ranks 96 countries" — 2015 Insight
  report, https://www.helpage.org/silo/files/global-agewatch-index-2015-insight-report.pdf .
  Canada ranked 5th (2015 ranking table, same PDF). Outcome indicators only. V: "They are all outcome indicators. They are neither process indicators (such as legislations…)" — 2015 Methodology update, https://www.helpage.org/silo/files/global-agewatch-index-2015-methodology-update.pdf .
- Provenance. V: "This update describes the objectives, definitions and data sources used for each indicator in the 2015 Index" (same PDF); per-indicator source lines with access dates, e.g. "Accessed: 22 May 2014".
- Missing data. V: "Data for this indicator is missing" (per-country notes, same PDF).
- Aggregation. V: "The methodology used to construct the Global AgeWatch Index is the same as that used for the Human Development Index (HDI)" (same PDF). Weighting sensitivity by the producer: not found in the 2014/2015 updates or 2014/2015 Insight reports; the 2013 methodology paper they cite was not retrievable (404).
- Status. Last ranking 2015. Successor "Global AgeWatch Insights" (2018, thematic, 12 low- and middle-income countries): U (host unreachable).
- Code, versioned inputs, AI: not found.

## Active Ageing Index (AAI; UNECE / European Commission)
- Scope. V: "it measures how much of older men and women's potential to contribute to the economy and society is used… AAI offers a flexible framework that can be applied to different countries and at national as well as subnational (regional and local) levels" — https://www.decadeofhealthyageing.org/find-knowledge/resources/databases-repositories/unece-active-ageing-index .
- Latest round: 2018 Analytical Report (DOI 10.18356/b167fed0-en): U. Official coverage EU-28; no Canadian calculation found: U.
- Indicator-level sources (EU-SILC, EU-LFS, EQLS, ESS), explicit expert-set domain weights: U (official methodology on statswiki.unece.org not reachable).
- Weighting uncertainty/sensitivity analysis exists in third-party work (Springer, doi:10.1007/s12062-016-9169-8): U. Code and versioned inputs: not found. AI: not found.

## Gateway to Global Aging Data (USC)
- Status notice. V: "This repository is under review for potential modification in compliance with Administration directives." — https://g2aging.org/ (also on the harmonized-data overview page).
- Versioned outputs. V: "…Harmonized [Study] dataset and Codebook, Version [Letter] as of [Month & Year]…" — https://g2aging.org/help/faqs .
- Comparability. V: "if the variables are similar but not strictly comparable, we explain that in each Harmonized codebook." (same page).
- Policy Explorer. V: policies "reference primary sources in most cases"; "each policy document is edited, formatted, assigned a DOI number" — https://pmc.ncbi.nlm.nih.gov/articles/PMC13376945/ (doi:10.1093/geronb/gbaf224).
- Canada: not found on the harmonized-data overview or in the Policy Explorer article (V, searched "Canad", "CLSA"). Harmonization code: not found (the FAQ's citation request covers "Harmonized Data or Codebooks"). AI: not found.

## WHO Ageing Data portal (UN Decade of Healthy Ageing)
- Scope. V: "brings together data on available global indicators relevant to monitoring the health and well-being of people aged 60 years and over" — https://platform.who.int/data/maternal-newborn-child-adolescent-ageing/ageing-data . Policy monitoring ("Percentage of countries with national plans, policies or strategies on ageing and health", 2018/2020): A. Country (national) level only: A.
- Provenance. A: Indicator Metadata Toolkit gives "definition, preferred data sources, method of measurement and limitations" for "35 core indicators"; GHO indicator metadata names sources.
- Reproducibility. A: values downloadable via the GHO OData API; processing code and dataset versions not found.
- Revisions. A: "these HALE estimates for the years 2000-2021 are not directly comparable with previously published WHO estimates" — https://www.who.int/data/gho/indicator-metadata-registry/imr-details/66 . AI: not found (A).

## PHAC Health Infobase (aging-related products)
- Products (A): "Health inequalities in older adults (65 years and older)" (updated 2026-05-25); "Falls among older adults in Canada: Data blog" (2026-11-24); CCDSS Data tool (2026-11-30). Outcome indicators; national and provincial.
- Provenance. A: per-figure sources with data year, e.g. "Source: Statistics Canada's Canadian Vital Statistics – Death Database 2024".
- Reproducibility. A: CCDSS "Download data package… ZIP with selected data (CSV), notes, tool link, data update and download dates" and an "API query"; inputs are aggregates: "Only aggregate numerator and denominator counts… are submitted to PHAC". Code: not found.
- Revisions and suppression. V (https://health-infobase.canada.ca/ccdss/technical-notes.html): "Historical administrative health data are re-extracted and processed as part of each annual surveillance cycle. Consequently, estimates for previously rep[orted fiscal years may change]"; estimates "are not reported when the corresponding unrounded count is less than 10"; "Estimates with a CV from 16.6% to 33.3% should be interpreted with caution". Changelog: not found.
- AI. A: a machine-readable "AI snapshot" view of the CCDSS chart (marked "Soft-hidden for launch"; no generated text). A 2024 chatbot prototype repository (phac-aspc/infobase-chatbot) exists; no live chatbot found.

## CIHI (Seniors and aging dashboard; Indicator Library)
- Scope. V: "Use this dashboard to monitor performance of provinces/territories and health regions in providing care for Canada's older adult population" — https://www.cihi.ca/en/dashboards/seniors-and-aging . Results updated November 2026 (A). Your Health System retired and consolidated (A).
- Provenance. A: indicator pages name source databases ("Data Sources: CCRS… IRRS") and numerator/denominator logic. V: "A new Data notes column has been added to the Download indicator data data set" — https://www.cihi.ca/en/enhancements-to-dashboards-and-indicator-library (dated enhancements page).
- Revisions and suppression. A: "The home care client profile was updated in 2026… Results up to 2024 were based on the previous profile"; "Results for Saskatchewan are suppressed due to data quality." Small-cell rule (1–4 suppressed): U.
- Ranking. A: "Top results" flag "results in the top 10% for the last 3 consecutive years"; no composite index. Code: not found. AI: none in public tools; internal use only (A).

## Our World in Data (OWID)
- Repository https://github.com/owid/etl (MIT; V: "Copyright (c) 2022 Global Change Data Lab"); last commit 2026-12-04 (A). National Canada profile: https://ourworldindata.org/profile/health/canada (V).
- V (docs/architecture/design/features-constraints.md): "To ensure our work is reproducible, we take our own snapshots of any upstream data that we use"; "To ensure that members of the public can run and audit our code, we have designed the ETL to be a standalone Python program"; datasets carry `source_checksum`.
- V (docs/guides/autoupdate-cli.md): "keeps all ETL versions the same. This means ETL and grapher datasets are overwritten on every update".
- V (docs/guides/data-work/update-charts.md): "You need to either approve or reject all the charts in the chart diff tool to be able to merge your PR."
- A: some snapshots are private (`r2:owid-snapshots-private/`); anomaly tool "Anomalist"; LLMs used in internal staff tooling ("AI summaries", "chart-critic"); no generative AI on the public site found.

## OxCGRT (Blavatnik School of Government)
- V: "This repository contains the final version of the Oxford Covid-19 Government Response Tracker (OxCGRT)" — https://github.com/OxCGRT/covid-policy-dataset (last commit 2023-06-26). Canadian subnational files: data/subnat_raw/OxCGRT_raw_CAN_v1.csv. Indicator "H8 Protection of elderly people" (codebook).
- V (covid-policy-tracker/documentation/interpretation_guide.md): "In order to save the webpage that we gained the information from, we webarchive the link."
- V (index_methodology.md): "If fewer than k-1 indicators are present for an index on any given day, the index calculation is rejected and no value is returned."
- A: index formula and equal weights published; robustness checks (PCA/PFA) mentioned in the working paper (U); index-computation code not found; data CC BY 4.0; no dataset DOI.

## European Observatory on Health Systems and Policies (HiT, HSPM)
- V: "Canada: health system review 2020", 3 November 2020 — https://eurohealthobservatory.who.int/publications/i/canada-health-system-review-2020 ; Canada country page lists the Health Systems and Policy Monitor and "Health Systems in Action Insight Series (2024)" — https://eurohealthobservatory.who.int/countries/canada .
- Narrative reviews; external review by national experts and the ministry of health (U); report-level citation; no code or datasets found (A). AI features: not found.
