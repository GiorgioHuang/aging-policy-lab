# Provenance audit — 2026-12-04T04:53:16+00:00

## A. Lineage integrity (every observation)

381 observations in 17 dataset versions: ok 381.

## Coverage

| Observations | Count |
|---|---:|
| manual CIHI transcription (not re-fetched) | 23 |
| null (suppressed at source; lineage only) | 7 |
| re-derived from the source | 334 |
| unscored Data Hub series (not re-derived) | 17 |
| **total** | **381** |

## B. Re-derivation from the original sources

| Indicator | Table | National GEO | Values | Match | Revised | Filter suspect | Other |
|---|---|---|---:|---:|---:|---:|---:|
| `demography.population_65plus` | 17100005 | Canada | 52 | 52 | 0 | 0 | 0 |
| `care_access.ltc_workforce_per_1k_65plus` | 14100202 | Canada | 50 | 50 | 0 | 0 | 0 |
| `financial_security.low_income_rate_65plus` | 11100135 | Canada | 12 | 12 | 0 | 0 | 0 |
| `financial_security.low_income_gap_65plus` | 11100135 | Canada | 12 | 12 | 0 | 0 | 0 |
| `digital_inclusion.internet_use_65plus` | 22100135 | Canada | 6 | 6 | 0 | 0 | 0 |
| `health.life_expectancy_65` | 13100389 | Canada | 2 | 2 | 0 | 0 | 0 |
| `health.hale_65` | 13100971 | Canada | 6 | 6 | 0 | 0 | 0 |
| `independence.disability_rate_65plus` | 13100374 | Canada | 4 | 4 | 0 | 0 | 0 |
| `independence.adl_difficulty_65plus` | 13100789 | Canada (excluding territories) | 4 | 4 | 0 | 0 | 0 |
| `independence.functional_health_65_74` | 13100966 | Canada (excluding territories) | 8 | 8 | 0 | 0 | 0 |
| `independence.functional_health_75plus` | 13100966 | Canada (excluding territories) | 8 | 8 | 0 | 0 | 0 |
| `health.perceived_health_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `health.mood_disorder_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `health.high_blood_pressure_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `health.diabetes_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `health.fruit_veg_65plus` | 13100096 | Canada (excluding territories) | 11 | 11 | 0 | 0 | 0 |
| `care_access.flu_immunization_65plus` | 13100096 | Canada (excluding territories) | 14 | 14 | 0 | 0 | 0 |
| `independence.arthritis_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `social_participation.community_belonging_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `social_participation.life_satisfaction_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |
| `care_access.regular_provider_65plus` | 13100096 | Canada (excluding territories) | 16 | 16 | 0 | 0 | 0 |

StatCan totals: match 317.


Per-capita values (re-derived from the two upstream counts vs the value HAPI scored): match 50.

NS LTC waitlist (offline, from the archived dataset): 16/16 annual means re-derived from the weekly reports match the stored values.
NS LTC beds: stored value(s) match the reading(s) ['CA-NS', 2026]: ['nursing-home permanent beds'] (readings: {'nursing-home permanent beds': 8159.0, 'all bed columns (NH + respite + RCF)': 8939.0}).

Not re-fetched (no machine-readable upstream; manual transcription):
- cihi_caregiver_distress: CIHI Your Health System (web table) — manual transcription
- cihi_ltc_beds: CIHI Long-Term Care Beds in Canada data table (2021) — manual transcription
- cihi_ccrs_ltc: CIHI CCRS/IRRS LTC Quick Stats 2024–2025 — manual transcription

## C. HAPI scores recomputed independently

174/174 stored scores agree with an independent recomputation (±0.01); duplicate year observations for scored indicators: 0.

