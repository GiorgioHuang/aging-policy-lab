"""Run the provenance audit and render its report (Markdown + JSON)."""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import hapi_check, lineage, rederive, spec


def coverage(conn, r: dict) -> dict:
    """Every observation of the snapshot instance, by how the audit checked it."""
    from ..indicators import hapi_v1
    from ..ingest.registry import all_connectors

    scored = {i["code"] for i in hapi_v1.INDICATORS}
    owner = {ind.code: c.name for c in all_connectors() for ind in c.indicators}
    rederived = {i["indicator"] for i in r.get("B_statcan", {}).get("indicators", [])
                 if "checks" in i}
    rederived |= {r["B_ns_waitlist"]["indicator"], r["B_ns_beds"]["indicator"]}
    with conn.cursor() as cur:
        cur.execute("""SELECT i.code, o.value IS NULL, count(*) FROM observation o
                         JOIN indicator i ON i.id = o.indicator_id GROUP BY 1, 2""")
        rows = cur.fetchall()
    cats: Counter = Counter()
    for code, is_null, n in rows:
        if is_null:
            cats["null (suppressed at source; lineage only)"] += n
        elif code in rederived:
            cats["re-derived from the source"] += n
        elif owner.get(code) in spec.MANUAL:
            cats["manual CIHI transcription (not re-fetched)"] += n
        elif code not in scored:
            cats["unscored Data Hub series (not re-derived)"] += n
        else:
            cats["scored, NOT re-derived"] += n
    return dict(cats)


def run(conn, *, network: bool = True) -> dict:
    out = {"run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "A_lineage": lineage.run(conn),
           "C_hapi": hapi_check.run(conn),
           "B_ns_waitlist": rederive.ns_waitlist(conn),
           "B_ns_beds": rederive.ns_beds(conn),
           "B_manual_sources": spec.MANUAL}
    if network:
        st = rederive.statcan(conn)
        out["B_statcan"] = st
        out["B_per_capita"] = rederive.per_capita(conn, st)
    out["coverage"] = coverage(conn, out)
    return out


def render(r: dict) -> str:
    a, c = r["A_lineage"], r["C_hapi"]
    lines = [f"# Provenance audit — {r['run_at']}", "",
             "## A. Lineage integrity (every observation)", "",
             f"{a['observations']} observations in {a['versions']} dataset versions: "
             + ", ".join(f"{k} {v}" for k, v in sorted(a["counts"].items())) + "."]
    for f in a["failures"][:20]:
        lines.append(f"- ✗ {f}")

    lines += ["", "## Coverage", "", "| Observations | Count |", "|---|---:|"]
    lines += [f"| {k} | {v} |" for k, v in sorted(r["coverage"].items())]
    lines += [f"| **total** | **{sum(r['coverage'].values())}** |"]

    lines += ["", "## B. Re-derivation from the original sources", ""]
    if "B_statcan" in r:
        tot = Counter()
        lines += ["| Indicator | Table | National GEO | Values | Match | Revised | Filter suspect "
                  "| Other |", "|---|---|---|---:|---:|---:|---:|---:|"]
        details = []
        for ind in r["B_statcan"]["indicators"]:
            if "spec_error" in ind:
                lines.append(f"| `{ind['indicator']}` | {ind['pid']} | | — | spec error | | | |")
                details += [f"- spec `{ind['indicator']}`: {p}" for p in ind["spec_error"]]
                tot["spec_error"] += 1
                continue
            n = Counter(ch["status"] for ch in ind["checks"])
            other = sum(v for k, v in n.items() if k not in ("match", "revised", "filter_suspect"))
            tot.update(n)
            lines.append(f"| `{ind['indicator']}` | {ind['pid']} | {ind['national_geo']} | "
                         f"{len(ind['checks'])} | "
                         f"{n['match']} | {n['revised']} | {n['filter_suspect']} | {other} |")
            for ch in ind["checks"]:
                if ch["status"] != "match":
                    details.append(f"- `{ind['indicator']}` {ch['key']}: {ch['status']} — "
                                   f"stored {ch['stored']}, upstream {ch.get('upstream')}"
                                   + (f", equals {ch['matches_member']}"
                                      if ch.get("matches_member") else "")
                                   + (f", UOM {ch.get('uom')}/{ch.get('scalar')}"
                                      if ch["status"] == "match_unit_flag" else ""))
        lines += ["", "StatCan totals: " + ", ".join(f"{k} {v}" for k, v in sorted(tot.items()))
                  + ".", ""] + details[:60]
        pc = r.get("B_per_capita", [])
        if pc:
            n = Counter(p["status"] for p in pc)
            lines += ["", "Per-capita values (re-derived from the two upstream counts vs the "
                      "value HAPI scored): " + ", ".join(f"{k} {v}" for k, v in sorted(n.items()))
                      + "."]
            lines += [f"- {p['indicator']} {p['key']}: scored {p['scored']}, re-derived "
                      f"{p['rederived']} ({p['status']})" for p in pc if p["status"] != "match"][:20]
    else:
        lines.append("_StatCan re-derivation not run (offline)._")

    w = r["B_ns_waitlist"]
    nm = sum(ch["status"] == "match" for ch in w["checks"])
    lines += ["", f"NS LTC waitlist (offline, from the archived dataset): {nm}/{len(w['checks'])} "
              "annual means re-derived from the weekly reports match the stored values."]
    b = r["B_ns_beds"]
    lines += ["NS LTC beds: stored value(s) match the reading(s) "
              + "; ".join(f"{ch['key']}: {ch['matches_reading'] or 'none'}" for ch in b["checks"])
              + f" (readings: {b['readings']})."]
    lines += ["", "Not re-fetched (no machine-readable upstream; manual transcription):"]
    lines += [f"- {k}: {v}" for k, v in r["B_manual_sources"].items()]

    lines += ["", "## C. HAPI scores recomputed independently", "",
              f"{c['agree']}/{c['scores_stored']} stored scores agree with an independent "
              f"recomputation (±0.01); duplicate year observations for scored indicators: "
              f"{len(c['duplicate_year_observations'])}."]
    lines += [f"- ✗ {m}" for m in c["mismatches"][:20]]
    return "\n".join(lines) + "\n"


def write(r: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "provenance-audit.json").write_text(json.dumps(r, indent=2, default=str) + "\n")
    (out_dir / "provenance-audit.md").write_text(render(r))
