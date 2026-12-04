"""Emit paper-ready Markdown tables from the live database.

`python -m hapi_pipeline.cli paper-tables` prints ready-to-paste Markdown for the
quantitative `[TODO: …]` slots in `papers/paper-1-observatory-design/paper.md`:

  1. Corpus counts (the v1 build, quantified).
  2. HAPI domain + composite scores, latest period per jurisdiction (§5.4 / Fig 4).
  3. Weighting sensitivity — composite under equal/expert/empirical (§5.3).
  4. Appendix: the synthetic ITS demonstration (execution + refusal; no DB).

Run it against a populated database (locally after `ingest`/`score`/`analyze`, or
against the production connection) and paste each block over the matching TODO.
Regenerate whenever the underlying data changes so the paper stays in sync.
"""
from __future__ import annotations

from .indicators import hapi_v1
from .indicators.weighting import DOMAINS, sensitivity

# Human-readable domain labels for the paper (order = weighting.DOMAINS).
DOMAIN_LABEL = {
    "health": "Health",
    "independence": "Independence",
    "social_participation": "Social Participation",
    "financial_security": "Financial Security",
    "care_access": "Care Access",
    "digital_inclusion": "Digital Inclusion",
}


def _fmt(v: float | None, nd: int = 1) -> str:
    return "—" if v is None else f"{v:.{nd}f}"


def corpus_counts(conn) -> str:
    """Markdown table of the instantiated corpus (§8 TODO)."""
    queries = [
        ("Policies", "SELECT count(*) FROM policy"),
        ("Indicators (distinct, observed)", "SELECT count(DISTINCT indicator_id) FROM observation"),
        ("Observations", "SELECT count(*) FROM observation"),
        ("Dataset versions", "SELECT count(*) FROM dataset_version"),
        ("Data sources", "SELECT count(*) FROM datasource"),
        ("HAPI scores", "SELECT count(*) FROM hapi_score"),
        ("Analytic findings", "SELECT count(*) FROM analysis_finding"),
        ("Literature references", "SELECT count(*) FROM literature"),
        ("Jurisdictions", "SELECT count(*) FROM jurisdiction"),
    ]
    lines = ["| Asset | Count |", "|---|---:|"]
    with conn.cursor() as cur:
        for label, q in queries:
            cur.execute(q)
            lines.append(f"| {label} | {cur.fetchone()[0]:,} |")
    return "\n".join(lines)


JURISDICTION_LABEL = {
    # National statistics describe Canada's population; they are not a measure of
    # federal policy performance.
    "CA": "Canada (national)",
    "CA-NS": "Nova Scotia",
}


def hapi_scores_table(conn) -> str:
    """Markdown domain-profile table: each domain's latest available score per
    jurisdiction (domains are measured in different survey years), and the
    expert-weighted composite of that full profile with its data years. The
    composite of the latest period alone is not shown: it often covers a single
    domain (see weighting_table)."""
    from .indicators.weighting import EXPERT, _composite, latest_profile, load_domain_scores

    by_jur = load_domain_scores(conn)
    if not by_jur:
        return "_No HAPI scores in the database — run `hapi score` first._"

    header = ["Jurisdiction", "Composite", "Data years"] + [DOMAIN_LABEL[d] for d in DOMAINS]
    lines = ["| " + " | ".join(header) + " |",
             "|" + "|".join(["---", "---:", "---"] + ["---:"] * len(DOMAINS)) + "|"]
    for code in sorted(by_jur):
        profile, as_of = latest_profile(by_jur[code])
        comp = _composite(profile, EXPERT)
        years = sorted({p[:4] for p in as_of.values()})
        span = years[0] if len(years) == 1 else f"{years[0]}–{years[-1]}"
        row = [JURISDICTION_LABEL.get(code, code), _fmt(comp, 0), span]
        row += [_fmt(profile[d], 0) if d in profile else "—" for d in DOMAINS]
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    lines.append(f"_HAPI v1 ({hapi_v1.METHOD_VERSION}); 0–100, higher is better. Each domain "
                 "shows its latest available score; Composite = expert-weighted mean of that "
                 "profile; Data years = the span of survey years it combines. '—' = no data "
                 "for that domain × jurisdiction._")
    return "\n".join(lines)


def weighting_table(conn) -> str:
    """Markdown for the weighting sensitivity analysis (§5.3 TODO)."""
    out = sensitivity(conn)
    schemes = out["schemes"]
    names = list(schemes)

    # Domain weights (normalized %).
    wlines = ["**Domain weights (normalized %):**", "",
              "| Domain | " + " | ".join(names) + " |",
              "|" + "|".join(["---"] + ["---:"] * len(names)) + "|"]
    for d in DOMAINS:
        cells = []
        for n in names:
            w = schemes[n]
            tot = sum(w.values()) or 1.0
            cells.append(f"{100 * w.get(d, 0.0) / tot:.1f}")
        wlines.append(f"| {DOMAIN_LABEL[d]} | " + " | ".join(cells) + " |")

    # The robustness test: composite of each jurisdiction's full domain profile
    # (latest available score per domain) under each scheme.
    clines = ["", "**Composite under each scheme — full domain profile "
              "(latest available score per domain):**", "",
              "| Jurisdiction | Domains | Vintages | " + " | ".join(names) + " |",
              "|" + "|".join(["---", "---:", "---"] + ["---:"] * len(names)) + "|"]
    max_spread = 0.0
    for r in out["profile_rows"]:
        comp = r["composite"]
        vals = [v for v in comp.values() if v is not None]
        if len(vals) >= 2:
            max_spread = max(max_spread, max(vals) - min(vals))
        years = sorted({p[:4] for p in r["as_of"].values()})
        vint = years[0] if len(years) == 1 else f"{years[0]}–{years[-1]}"
        clines.append(f"| {JURISDICTION_LABEL.get(r['jurisdiction'], r['jurisdiction'])} | "
                      f"{r['n_domains']} | {vint} | "
                      + " | ".join(_fmt(comp[n]) for n in names) + " |")
    order = out["ordering"]
    invariant = len({tuple(v) for v in order.values()}) == 1
    clines.append("")
    clines.append(f"_Max composite spread across schemes: **{max_spread:.1f} points**. "
                  "Ordering (high → low): "
                  + "; ".join(f"{n}: {' > '.join(JURISDICTION_LABEL.get(j, j) for j in order[n])}"
                              for n in names)
                  + (" — **invariant** across schemes." if invariant
                     else " — **changes with the weighting scheme.**")
                  + " expert = v1 default; empirical = coefficient-of-variation, "
                  "indicative while coverage is two jurisdictions._")

    # Latest period alone, for reference: often a single (newest) domain.
    llines = ["", "**Composite at the latest period alone (reference):**", "",
              "| Jurisdiction | Period | Domains | " + " | ".join(names) + " |",
              "|" + "|".join(["---", "---", "---:"] + ["---:"] * len(names)) + "|"]
    for r in out["rows"]:
        llines.append(f"| {JURISDICTION_LABEL.get(r['jurisdiction'], r['jurisdiction'])} | "
                      f"{r['period']} | {r['n_domains']} | "
                      + " | ".join(_fmt(r["composite"][n]) for n in names) + " |")
    if any(r["n_domains"] < 2 for r in out["rows"]):
        llines.append("")
        llines.append("_A single-domain period gives the same composite under any "
                      "weights; it is not evidence of robustness._")
    return "\n".join(wlines + clines + llines)


def its_appendix() -> str:
    """The appendix ITS example: synthetic, independent of the database (§A)."""
    from .analytics import synthetic
    return synthetic.render_markdown(synthetic.demo())


def render(conn) -> str:
    """Full Markdown report: all four blocks with headings + paste hints."""
    sections = [
        ("§8 — Corpus counts (the v1 build)", corpus_counts(conn)),
        ("§5.4 / Figure 4 — HAPI domain + composite scores", hapi_scores_table(conn)),
        ("§5.3 — Weighting sensitivity", weighting_table(conn)),
        ("Appendix — synthetic ITS demonstration (no policy, no real outcome)",
         its_appendix()),
    ]
    parts = ["<!-- Generated by `hapi paper-tables`. Paste each block over the "
             "matching [TODO] in paper.md. -->"]
    for title, body in sections:
        parts.append(f"\n## {title}\n\n{body}")
    return "\n".join(parts)
