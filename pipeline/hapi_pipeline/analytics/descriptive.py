"""Descriptive analytics (docs/07 §2) — trends only, no causal interpretation.

Trends, percent change, and slope over an indicator series. These are useful for
exploration and ALWAYS carry evidence_strength `descriptive` — they cannot establish
causation (that needs the quasi-experimental designs in its.py).
"""
from __future__ import annotations

from datetime import date

from ..indicators import percapita


def _raw_series(cur, indicator_code: str, jurisdiction_code: str) -> list[tuple[date, float]]:
    """Ordered (period_start, stored value) using the latest dataset version per period."""
    cur.execute(
        """
        SELECT ps, value FROM (
            SELECT lower(o.period) AS ps, o.value AS value,
                   row_number() OVER (
                       PARTITION BY o.indicator_id, o.jurisdiction_id, o.period
                       ORDER BY (dv.source_version LIKE 'fixture:%%') ASC,
                                o.dataset_version_id DESC
                   ) AS rn
              FROM observation o
              JOIN indicator i        ON i.id = o.indicator_id
              JOIN jurisdiction j     ON j.id = o.jurisdiction_id
              JOIN dataset_version dv ON dv.id = o.dataset_version_id
             WHERE i.code = %s AND j.code = %s AND o.value IS NOT NULL
        ) ranked
        WHERE rn = 1
        ORDER BY ps
        """,
        (indicator_code, jurisdiction_code),
    )
    return [(ps, float(v)) for ps, v in cur.fetchall()]


def load_series(cur, indicator_code: str, jurisdiction_code: str) -> list[tuple[date, float]]:
    """Ordered (period_start, value) in the indicator's reported units.

    Count indicators with a per-capita rule (workers, beds, people waiting) are
    stored as raw counts; they are converted here exactly as HAPI scoring converts
    them (indicators.percapita), and periods without a usable denominator are
    dropped rather than divided by another year's population."""
    raw = _raw_series(cur, indicator_code, jurisdiction_code)
    pc = percapita.rule(indicator_code)
    if not pc:
        return raw
    denom = sorted((ps.year, v) for ps, v in _raw_series(cur, pc["denominator"], jurisdiction_code))
    out = []
    for ps, v in raw:
        value, _d, _dy = percapita.apply(v, pc, denom, ps.year)
        if value is not None:
            out.append((ps, value))
    return out


def _ols_slope(values: list[float]) -> float:
    """Least-squares slope of value on its 0-based step index."""
    n = len(values)
    xs = list(range(n))
    mx = sum(xs) / n
    my = sum(values) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0
    return sum((xs[i] - mx) * (values[i] - my) for i in range(n)) / denom


def trend(series: list[tuple[date, float]]) -> dict:
    """Summarize a series: start/end, percent change, slope per step, direction."""
    values = [v for _, v in series]
    start, end = values[0], values[-1]
    pct = None if start == 0 else (end - start) / start * 100.0
    slope = _ols_slope(values)
    direction = "rising" if slope > 0 else "falling" if slope < 0 else "flat"
    return {
        "from": series[0][0].isoformat(),
        "to": series[-1][0].isoformat(),
        "n": len(values),
        "start_value": round(start, 3),
        "end_value": round(end, 3),
        "pct_change": None if pct is None else round(pct, 1),
        "slope_per_step": round(slope, 3),
        "direction": direction,
    }
