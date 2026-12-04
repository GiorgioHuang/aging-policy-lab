"""Independent re-derivation specs for the provenance audit (layer B).

Written from each source's published structure (StatCan table dimensions and
member names as listed by the live table, NS Open Data field names) and each
indicator's published definition — NOT from the connector code. Members are
matched by exact string, where the connectors match tolerantly; if a member here
does not exist in the live table, the audit lists the candidates instead of
guessing.

A StatCan spec selects exactly one row per (GEO, REF_DATE) and records the unit
(UOM) and scaling (SCALAR_FACTOR) the value must carry.
"""
from __future__ import annotations

GEO = {"Canada": "CA", "Nova Scotia": "CA-NS"}
# Survey tables (CCHS, CHSS, functional health) publish the national estimate as
# "Canada (excluding territories)": their CA series exclude Yukon, NWT, Nunavut.
GEO_EXCL_TERRITORIES = {"Canada (excluding territories)": "CA", "Nova Scotia": "CA-NS"}
_SURVEY_TABLES = {"13100096", "13100789", "13100966"}

# The CCHS characteristic table: 65+, both sexes, statistic Percent.
_CCHS = {"Age group": "65 years and over", "Sex": "Both sexes", "Characteristics": "Percent"}

STATCAN: dict[str, dict] = {
    "demography.population_65plus": {
        "pid": "17100005", "uom": "Persons",
        "where": {"Gender": "Total - gender", "Age group": "65 years and older"}},
    "care_access.ltc_workforce_per_1k_65plus": {
        "pid": "14100202", "uom": "Persons",
        "where": {"Type of employee": "All employees",
                  "North American Industry Classification System (NAICS)":
                      "Nursing and residential care facilities [623]"}},
    "financial_security.low_income_rate_65plus": {
        "pid": "11100135", "uom": "Percent",
        "where": {"Persons in low income": "Persons 65 years and over",
                  "Low income lines": "Low income measure after tax",
                  "Statistics": "Percentage of persons in low income"}},
    "financial_security.low_income_gap_65plus": {
        "pid": "11100135", "uom": "Percent",
        "where": {"Persons in low income": "Persons 65 years and over",
                  "Low income lines": "Low income measure after tax",
                  "Statistics": "Average gap ratio"}},
    "digital_inclusion.internet_use_65plus": {
        "pid": "22100135", "uom": "Percent",
        "where": {"Internet use from any location": "Internet use",
                  "Age group": "65 years and over"}},
    "health.life_expectancy_65": {
        "pid": "13100389", "uom": "Years",
        "where": {"Age group": "At age 65", "Sex": "Both sexes",
                  "Characteristics": "Life expectancy"}},
    "health.hale_65": {
        "pid": "13100971", "uom": "Years",
        "where": {"Age group": "At age 65", "Sex": "Both sexes",
                  "Income group": "All income groups",
                  "Characteristics": "Health-adjusted life expectancy"}},
    "independence.disability_rate_65plus": {
        "pid": "13100374", "uom": "Percent",
        "where": {"Age group": "65 years and over", "Gender": "Total, gender",
                  "Disability": "Persons with disabilities",
                  "Estimates": "Percentage of persons"}},
    "independence.adl_difficulty_65plus": {
        "pid": "13100789", "uom": "Percent",
        "where": {"Age group": "65 years and over (total)", "Sex": "Both sexes",
                  "Indicators": "Instrumental and basic activities of daily living "
                                "classification: Severe impairment or total impairment",
                  "Characteristics": "Percent"}},
    "independence.functional_health_65_74": {
        "pid": "13100966", "uom": "Percent",
        "where": {"Age group": "65 to 74 years", "Sex": "Both sexes",
                  "Domains": "Very good to perfect functional health",
                  "Characteristics": "Percentage"}},
    "independence.functional_health_75plus": {
        "pid": "13100966", "uom": "Percent",
        "where": {"Age group": "75 years and over", "Sex": "Both sexes",
                  "Domains": "Very good to perfect functional health",
                  "Characteristics": "Percentage"}},
    # CCHS (13-10-0096): one Indicators member per HAPI indicator.
    "health.perceived_health_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Perceived health, very good or excellent"}},
    "health.mood_disorder_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Mood disorder"}},
    "health.high_blood_pressure_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "High blood pressure"}},
    "health.diabetes_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Diabetes"}},
    "health.fruit_veg_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators":
                  "Fruit and vegetable consumption, 5 times or more per day"}},
    "care_access.flu_immunization_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Influenza immunization in the past 12 months"}},
    "independence.arthritis_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Arthritis (15 years and over)"}},
    "social_participation.community_belonging_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators":
                  "Sense of belonging to local community, somewhat strong or very strong"}},
    "social_participation.life_satisfaction_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Life satisfaction, satisfied or very satisfied"}},
    "care_access.regular_provider_65plus": {
        "pid": "13100096", "uom": "Percent",
        "where": {**_CCHS, "Indicators": "Has a regular healthcare provider"}},
}

# Count indicators reported per 1,000 pop 65+ (re-derived from the two upstream
# counts, not from the stored values).
PER_CAPITA = {
    "care_access.ltc_workforce_per_1k_65plus": "demography.population_65plus",
}

# Sources with no machine-readable upstream: transcribed by hand from CIHI
# publications (see ingest/fixtures/README.md). Reported, not re-fetched.
MANUAL = {
    "cihi_caregiver_distress": "CIHI Your Health System (web table) — manual transcription",
    "cihi_ltc_beds": "CIHI Long-Term Care Beds in Canada data table (2021) — manual transcription",
    "cihi_ccrs_ltc": "CIHI CCRS/IRRS LTC Quick Stats 2024–2025 — manual transcription",
}


def geo_map(pid: str) -> dict[str, str]:
    """GEO label -> jurisdiction for a table (national label differs for surveys)."""
    return GEO_EXCL_TERRITORIES if pid in _SURVEY_TABLES else GEO
