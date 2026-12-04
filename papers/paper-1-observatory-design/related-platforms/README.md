# Related-platform comparison — method

Purpose: place the observatory against existing platforms on the properties the
paper claims (provenance, reproducibility, failure handling), plus index
transparency and AI-generated text. The comparison describes what each platform
*documents publicly*; it is not a quality ranking, and a platform that does not
aim at a property is not deficient for lacking it.

## Platforms

Chosen before scoring, in three groups:

- **Aging indices and aging data portals:** HelpAge Global AgeWatch Index;
  Active Ageing Index (UNECE/EC); Gateway to Global Aging Data (USC), incl. its
  policy documentation; WHO ageing data for the Decade of Healthy Ageing.
- **Canadian health-data reporting:** PHAC Health Infobase (aging-related
  tools); CIHI seniors / long-term-care / home-care reporting.
- **Exemplars of data practice or policy tracking (not aging-specific):** Our
  World in Data; Oxford COVID-19 Government Response Tracker (OxCGRT); European
  Observatory on Health Systems and Policies (HSPM, HiT reviews).

## Dimensions and levels

| Dim | Question | Levels |
|---|---|---|
| D0 | Scope and status | aging-specific or general; Canada coverage (national / provincial / none); policy content, outcome indicators or both; active or discontinued, last release |
| D1 | Provenance granularity | 0 none · 1 dataset- or report-level citation · 2 indicator-level source (names the table or survey) · 3 value-level lineage (each value tied to a source version, vintage, snapshot or checksum) |
| D2 | Reproducibility | processing code public (y/n) · inputs archived with versions (y/n) · documented rebuild of published numbers by a third party (y/n) |
| D3 | Revision and failure handling | documented: upstream revisions · missing/suppressed values · changelog/errata · behaviour when data are insufficient |
| D4 | Composite index transparency | weights published · weighting sensitivity published · ranking robustness reported (n/a if no index) |
| D5 | AI-generated text | none · present without checks · present with citation checking · present with published evaluation |

## Evidence rule

Every cell is backed by a URL and a short quote from the platform's own pages,
methodology reports or code, recorded in `evidence.md` with the access date.
"Not found" means it was looked for in the places listed and not found; it is
reported as "not documented", never as "absent". Cells were researched
independently per platform and then checked against the cited source.
