"""Per-capita conversion shared by HAPI scoring and analytics.

Count indicators (workers, beds, people waiting) are stored as the raw counts the
source publishes. An indicator with a ``per_capita`` rule in ``hapi_v1`` is
*reported* as ``count / denominator × scale`` (e.g. workers per 1,000 pop 65+).
Scoring and analytics must apply the same rule, or a trend or ITS would describe
raw counts under a per-capita name.

Denominator lookup (population moves slowly, but not backwards in time):
  * the same year if present;
  * else carried forward from the latest earlier year, at most
    ``MAX_CARRY_FORWARD`` years (recorded by the caller);
  * never carried *backward*: a year before the denominator series starts has no
    per-capita value.
"""
from __future__ import annotations

from . import hapi_v1

MAX_CARRY_FORWARD = 2  # years


def rule(indicator_code: str) -> dict | None:
    """The indicator's per_capita rule from hapi_v1, if any."""
    for ind in hapi_v1.INDICATORS:
        if ind["code"] == indicator_code:
            return ind.get("per_capita")
    return None


def lookup_denominator(series: list[tuple[int, float]] | None,
                       year: int) -> tuple[float | None, int | None]:
    """(value, year it is from) for `year` from a sorted (year, value) series."""
    if not series:
        return None, None
    best = next((yv for yv in reversed(series) if yv[0] <= year), None)
    if best is None or year - best[0] > MAX_CARRY_FORWARD:
        return None, None
    return best[1], best[0]


def apply(raw: float, per_capita: dict, denom_series: list[tuple[int, float]] | None,
          year: int) -> tuple[float | None, float | None, int | None]:
    """(value in indicator units, denominator used, denominator year) or Nones."""
    denom, denom_year = lookup_denominator(denom_series, year)
    if not denom:
        return None, None, None
    return raw / denom * per_capita["scale"], denom, denom_year
