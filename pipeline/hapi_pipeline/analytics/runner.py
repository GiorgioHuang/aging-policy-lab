"""Compute and persist analytic findings (docs/07 §5).

Each finding records its `method` (how it was computed) and, separately, its
`evidence_strength` (what it can support — migration 0011):
  * a descriptive trend for every policy→indicator link: 'descriptive';
  * interrupted-time-series runs: 'demonstration_only'. They show the software
    executing (and refusing on thin data); they do not estimate policy effects.
No finding is labelled causal. Findings upsert by slug (idempotent, recomputable).
"""
from __future__ import annotations

import json
from datetime import date

from ..indicators import percapita
from . import descriptive, its

# Illustrative worked-ITS example (docs/07 §7): the NS community-pharmacy
# primary-care series has enough monthly points to demonstrate the estimator.
ITS_INDICATOR = "care_access.pharmacy_primary_care_visits"
ITS_JURISDICTION = "CA-NS"
ITS_INTERVENTION = date(2023, 8, 1)

TIER1_ASSUMPTIONS = "Descriptive trend only — shows co-movement, not causation."
TIER1_LIMITS = (
    "Association, not causation: no control group, no adjustment for coincident "
    "events (e.g. the pandemic, demographic shifts, other policies)."
)
ITS_LIMITS = (
    "Short monthly series and an ILLUSTRATIVE intervention date chosen to "
    "demonstrate the estimator — not a specific dated policy event. Treat the "
    "coefficients as a methods demonstration: wide CIs, "
    "possible seasonality/ramp-up, single treated unit, no control series."
)

# Real, dated policy-event ITS on the long annual NS series. These tie a specific
# continuing-care policy to a plausibly-affected indicator. Still strongly
# caveated (annual data, single treated unit, no control), but — unlike the
# illustrative example above — the intervention is an actual dated policy.
REAL_ITS_LIMITS = (
    "Quasi-experimental ITS on a SINGLE annual series with no control group: the "
    "estimate assumes the pre-intervention trend would have continued absent the "
    "policy, and cannot separate the policy from coincident events (pandemic "
    "recovery, demographic ageing, other concurrent policies). Annual cadence "
    "means few post-intervention points and wide confidence intervals; a policy's "
    "effect on capacity/utilization also typically lags. Interpret as a structured, "
    "auditable starting point for evaluation, not an effect estimate."
)

REAL_ITS = [
    {
        "indicator": "care_access.ltc_waitlist_ns",
        "jurisdiction": "CA-NS",
        "policy_title": "Long-Term Care: Build, Renovate, Replace",
        "intervention": date(2022, 9, 1),
        "title": "ITS: NS long-term-care waitlist around the 2022 LTC capital plan",
    },
    {
        "indicator": "care_access.ltc_workforce_per_1k_65plus",
        "jurisdiction": "CA-NS",
        "policy_title": "Continuing Care Assistant Workforce Strategy",
        "intervention": date(2022, 10, 1),
        "title": "ITS: NS nursing & residential-care workforce around the 2022 CCA strategy",
    },
]


def _upsert(cur, *, slug, title, evidence_strength, method, policy_id, indicator_code,
            jurisdiction_code, window_spec, result, assumptions, limitations):
    cur.execute(
        """INSERT INTO analysis_finding
               (slug, title, evidence_strength, method, policy_id, indicator_code,
                jurisdiction_code, window_spec, result, assumptions, limitations)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT (slug) DO UPDATE SET
               title=EXCLUDED.title, evidence_strength=EXCLUDED.evidence_strength, method=EXCLUDED.method,
               policy_id=EXCLUDED.policy_id, indicator_code=EXCLUDED.indicator_code,
               jurisdiction_code=EXCLUDED.jurisdiction_code,
               window_spec=EXCLUDED.window_spec, result=EXCLUDED.result,
               assumptions=EXCLUDED.assumptions, limitations=EXCLUDED.limitations""",
        (slug, title, evidence_strength, method, policy_id, indicator_code, jurisdiction_code,
         json.dumps(window_spec), json.dumps(result), assumptions, limitations),
    )


def _with_series(result: dict, cur, code: str, series) -> dict:
    """Attach the exact series analysed and its reported unit, so a chart of the
    finding plots what was computed (per-capita indicators are not raw counts)."""
    pc = percapita.rule(code)
    if pc:
        unit = pc["unit"]
    else:
        cur.execute("SELECT unit FROM indicator WHERE code = %s", (code,))
        row = cur.fetchone()
        unit = row[0] if row else None
    return {**result, "unit": unit,
            "series": [[d.isoformat(), round(v, 4)] for d, v in series]}


def run_analyses(conn) -> int:
    written = 0
    with conn.cursor() as cur:
        # Findings are fully recomputable from policies + observations. Clear them
        # first so retired indicators and superseded slugs don't linger as orphans
        # (the observation store is append-only, but findings are derived state).
        cur.execute("DELETE FROM analysis_finding")

        # ── Descriptive: ONE trend per (indicator, jurisdiction),
        #    overlaying every policy that targets it (no per-policy duplicates) ──
        cur.execute(
            """SELECT pi.policy_id, p.title, p.released_at, j.code AS jur,
                      i.code AS ind, i.name AS iname
                 FROM policy_indicator pi
                 JOIN policy p ON p.id = pi.policy_id
                 JOIN jurisdiction j ON j.id = p.jurisdiction_id
                 JOIN indicator i ON i.id = pi.indicator_id"""
        )
        groups: dict[tuple[str, str], list] = {}
        inames: dict[str, str] = {}
        for policy_id, ptitle, released_at, pjur, ind, iname in cur.fetchall():
            geo = "CA-NS" if pjur == "CA-NS" else "CA"  # national series for federal policies
            groups.setdefault((ind, geo), []).append((policy_id, ptitle, released_at))
            inames[ind] = iname
        geo_label = {"CA-NS": "Nova Scotia", "CA": "Canada"}
        for (ind, geo), members in groups.items():
            series = descriptive.load_series(cur, ind, geo)
            if len(series) < 2:
                continue
            members = sorted(members, key=lambda m: m[2] or date.max)
            events = [{"title": t, "date": r.isoformat() if r else None} for (_pid, t, r) in members]
            tr = descriptive.trend(series)
            tr["policy_events"] = events
            tr["policy_event"] = events[0]["date"] if events else None  # back-compat
            _upsert(
                cur,
                slug=f"trend:{ind}:{geo}",
                title=f"{inames.get(ind) or ind} · {geo_label.get(geo, geo)}",
                evidence_strength="descriptive",
                method="trend",
                policy_id=members[0][0],  # primary (earliest-dated) linked policy
                indicator_code=ind,
                jurisdiction_code=geo,
                window_spec={"from": tr["from"], "to": tr["to"],
                             "policies": [e["title"] for e in events]},
                result=_with_series(tr, cur, ind, series),
                assumptions=TIER1_ASSUMPTIONS,
                limitations=TIER1_LIMITS,
            )
            written += 1

        # ── ITS demonstration (evidence_strength: demonstration_only) ────────────────────────────────────────
        series = descriptive.load_series(cur, ITS_INDICATOR, ITS_JURISDICTION)
        if series:
            cur.execute(
                "SELECT id FROM policy WHERE title = %s",
                ("Action for Health: Nova Scotia's Health Plan",),
            )
            row = cur.fetchone()
            policy_id = row[0] if row else None
            res = _with_series(its.interrupted_time_series(series, ITS_INTERVENTION),
                               cur, ITS_INDICATOR, series)
            _upsert(
                cur,
                slug=f"its:{ITS_INDICATOR}:{ITS_JURISDICTION}",
                title="ITS: NS community pharmacy primary-care visits (illustrative)",
                evidence_strength="demonstration_only",
                method="its",
                policy_id=policy_id,
                indicator_code=ITS_INDICATOR,
                jurisdiction_code=ITS_JURISDICTION,
                window_spec={"from": series[0][0].isoformat(),
                             "to": series[-1][0].isoformat(),
                             "intervention": ITS_INTERVENTION.isoformat(),
                             "n_pre": res.get("n_pre"), "n_post": res.get("n_post")},
                result=res,
                assumptions=its.ASSUMPTIONS,
                limitations=f"{its.DEMONSTRATION_ONLY} {ITS_LIMITS}",
            )
            written += 1

        # ── ITS demonstrations on dated NS policy events (demonstration_only) ──
        for spec in REAL_ITS:
            series = descriptive.load_series(cur, spec["indicator"], spec["jurisdiction"])
            if not series:
                continue
            cur.execute("SELECT id FROM policy WHERE title = %s", (spec["policy_title"],))
            row = cur.fetchone()
            policy_id = row[0] if row else None
            res = _with_series(its.interrupted_time_series(series, spec["intervention"]),
                               cur, spec["indicator"], series)
            _upsert(
                cur,
                slug=f"its:{spec['indicator']}:{spec['jurisdiction']}",
                title=spec["title"],
                evidence_strength="demonstration_only",
                method="its",
                policy_id=policy_id,
                indicator_code=spec["indicator"],
                jurisdiction_code=spec["jurisdiction"],
                window_spec={"from": series[0][0].isoformat(),
                             "to": series[-1][0].isoformat(),
                             "intervention": spec["intervention"].isoformat(),
                             "policy": spec["policy_title"],
                             "n_pre": res.get("n_pre"), "n_post": res.get("n_post")},
                result=res,
                assumptions=its.ASSUMPTIONS,
                limitations=f"{its.DEMONSTRATION_ONLY} {REAL_ITS_LIMITS}",
            )
            written += 1

        conn.commit()
    return written
