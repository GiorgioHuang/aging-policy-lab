"""Synthetic interrupted-time-series example (Paper 1, Appendix).

A clearly synthetic annual series with KNOWN parameters, used only to show the
ITS software behaving as specified:
  * execution  — on enough data it runs and recovers the true parameters;
  * refusal    — with fewer than MIN_PER_SEGMENT points on a side it returns
                 'insufficient_data' and reports no coefficients.

This example demonstrates software behavior; it does not estimate a policy
effect. Passing the minimum-points check establishes computational eligibility,
not adequate causal identification. There is no policy and no real outcome here.

The series is generated deterministically (fixed seed) and committed with its
SHA-256 (papers/paper-1-observatory-design/data/synthetic_its.csv); the test
suite checks the generator reproduces the file byte for byte and that an
independent pure-Python OLS + Newey-West implementation reproduces the
estimator's coefficients and standard errors (tests/test_synthetic_its.py).
"""
from __future__ import annotations

import hashlib
import random
from datetime import date
from pathlib import Path

from . import its

SEED = 20261204
FIRST_YEAR = 2005
N_PRE, N_POST = 12, 8
INTERVENTION = date(FIRST_YEAR + N_PRE, 1, 1)  # first post-period point
# y_t = 50 + 0.5 t - 4.0 post_t - 0.6 (t - t0 + 1) post_t + e_t,  e_t ~ N(0, 0.8^2)
TRUE = {"intercept": 50.0, "pre_trend": 0.5, "level_change": -4.0, "slope_change": -0.6}
NOISE_SD = 0.8

CSV_PATH = (Path(__file__).resolve().parents[3]
            / "papers" / "paper-1-observatory-design" / "data" / "synthetic_its.csv")


def generate() -> list[tuple[date, float]]:
    """The synthetic series, rounded to 3 decimals (what the CSV stores)."""
    rng = random.Random(SEED)
    out = []
    for t in range(N_PRE + N_POST):
        post = 1.0 if t >= N_PRE else 0.0
        after = float(t - N_PRE + 1) if t >= N_PRE else 0.0
        y = (TRUE["intercept"] + TRUE["pre_trend"] * t + TRUE["level_change"] * post
             + TRUE["slope_change"] * after + rng.gauss(0.0, NOISE_SD))
        out.append((date(FIRST_YEAR + t, 1, 1), round(y, 3)))
    return out


def to_csv(series: list[tuple[date, float]]) -> str:
    lines = ["period_start,value"] + [f"{d.isoformat()},{v:.3f}" for d, v in series]
    return "\n".join(lines) + "\n"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def demo() -> dict:
    """Run the estimator on the full series (execution) and on the series cut to
    two post-period points (refusal)."""
    series = generate()
    cut = series[: N_PRE + 2]
    return {
        "csv_sha256": sha256(to_csv(series)),
        "true": TRUE,
        "execution": its.interrupted_time_series(series, INTERVENTION),
        "refusal": its.interrupted_time_series(cut, INTERVENTION),
    }


def render_markdown(out: dict) -> str:
    """Appendix tables for the paper (`hapi its-demo`)."""
    ex, rf = out["execution"], out["refusal"]
    lines = [
        f"Synthetic series: {N_PRE + N_POST} annual points ({FIRST_YEAR}–"
        f"{FIRST_YEAR + N_PRE + N_POST - 1}), intervention {INTERVENTION.year}, seed {SEED}; "
        f"`synthetic_its.csv` SHA-256 `{out['csv_sha256'][:16]}…`.",
        "",
        "| Term | True value | Estimate | 95% CI | Covers true value |",
        "|---|---:|---:|---|---|",
    ]
    for k, label in (("intercept", "Intercept"), ("pre_trend", "Pre-trend"),
                     ("level_change", "Level change"), ("slope_change", "Slope change")):
        t = ex[k]
        covers = "yes" if t["ci_low"] <= out["true"][k] <= t["ci_high"] else "no"
        lines.append(f"| {label} | {out['true'][k]} | {t['coef']} | "
                     f"{t['ci_low']} .. {t['ci_high']} | {covers} |")
    lines += [
        "",
        f"Execution: status `{ex['status']}` (n_pre/post {ex['n_pre']}/{ex['n_post']}), "
        f"R² = {ex['r_squared']}. Refusal (series cut to {rf['n_pre']}/{rf['n_post']}): "
        f"status `{rf['status']}` — {rf['note']}",
        "",
        "_" + its.DEMONSTRATION_ONLY + "_",
    ]
    return "\n".join(lines)
