"""Audit layer C — recompute every stored HAPI score independently.

A second, minimal implementation of the published method (hapi_v1: per-capita
rule, min-max normalisation with clipping, direction, weighted means), reading
observations directly and rounding only at the end. Stored scores must agree to
within 0.01 (the engine rounds each normalised input to 2 decimals before
averaging). Also checks that no scored indicator has two observations for one
jurisdiction-year, which would make the engine's per-year pick arbitrary.
"""
from __future__ import annotations

from ..indicators import hapi_v1

TOLERANCE = 0.011


def _authoritative(cur) -> dict[tuple[str, str, int], list[float]]:
    """(code, jurisdiction, year) -> values of the authoritative version per period
    (live before fixture, then newest version)."""
    cur.execute(
        """SELECT code, jcode, yr, value FROM (
             SELECT i.code AS code, j.code AS jcode,
                    extract(year FROM lower(o.period))::int AS yr, o.value,
                    row_number() OVER (PARTITION BY o.indicator_id, o.jurisdiction_id, o.period
                                       ORDER BY (dv.source_version LIKE 'fixture:%%'),
                                                dv.id DESC) AS rn
               FROM observation o
               JOIN indicator i ON i.id = o.indicator_id
               JOIN jurisdiction j ON j.id = o.jurisdiction_id
               JOIN dataset_version dv ON dv.id = o.dataset_version_id) x
           WHERE rn = 1 AND value IS NOT NULL""")
    out: dict[tuple[str, str, int], list[float]] = {}
    for code, jcode, yr, value in cur.fetchall():
        out.setdefault((code, jcode, int(yr)), []).append(float(value))
    return out


def _denominator(obs, code: str, jcode: str, year: int, max_forward: int = 2):
    years = sorted(y for (c, j, y) in obs if c == code and j == jcode and y <= year)
    if not years or year - years[-1] > max_forward:
        return None
    return obs[(code, jcode, years[-1])][0]


def run(conn) -> dict:
    with conn.cursor() as cur:
        obs = _authoritative(cur)
        cur.execute(
            """SELECT j.code, h.domain, extract(year FROM h.period)::int, h.score
                 FROM hapi_score h JOIN jurisdiction j ON j.id = h.jurisdiction_id
                WHERE h.method_version = %s""", (hapi_v1.METHOD_VERSION,))
        stored = {(j, d, int(y)): float(s) for j, d, y, s in cur.fetchall()}

    scored = {i["code"] for i in hapi_v1.INDICATORS}
    duplicates = sorted(f"{c} {j} {y}" for (c, j, y), v in obs.items()
                        if c in scored and len(v) > 1)

    recomputed: dict[tuple[str, str, int], float] = {}
    cells = sorted({(j, y) for (c, j, y) in obs if c in scored})
    for jcode, year in cells:
        by_domain: dict[str, list[tuple[float, float]]] = {}
        for ind in hapi_v1.INDICATORS:
            vals = obs.get((ind["code"], jcode, year))
            if not vals:
                continue
            value = vals[0]
            pc = ind.get("per_capita")
            if pc:
                denom = _denominator(obs, pc["denominator"], jcode, year)
                if not denom:
                    continue
                value = value / denom * pc["scale"]
            lo, hi = ind["normalization"]["min"], ind["normalization"]["max"]
            pct = min(100.0, max(0.0, (value - lo) / (hi - lo) * 100.0))
            if ind["direction"] != "higher_is_better":
                pct = 100.0 - pct
            by_domain.setdefault(ind["domain"], []).append((pct, ind["weight"]))
        if not by_domain:
            continue
        domain_scores = {d: sum(p * w for p, w in xs) / sum(w for _, w in xs)
                         for d, xs in by_domain.items()}
        for d, s in domain_scores.items():
            recomputed[(jcode, d, year)] = s
        dw = {d: hapi_v1.DOMAIN_WEIGHTS.get(d, 1.0) for d in domain_scores}
        recomputed[(jcode, "overall", year)] = (
            sum(domain_scores[d] * dw[d] for d in domain_scores) / sum(dw.values()))

    mismatches = []
    for key in sorted(set(stored) | set(recomputed)):
        a, b = stored.get(key), recomputed.get(key)
        if a is None or b is None or abs(a - b) > TOLERANCE:
            mismatches.append({"key": list(key), "stored": a,
                               "recomputed": None if b is None else round(b, 4)})
    return {"scores_stored": len(stored), "scores_recomputed": len(recomputed),
            "agree": len(stored) - sum(1 for m in mismatches if m["stored"] is not None),
            "mismatches": mismatches, "duplicate_year_observations": duplicates}
