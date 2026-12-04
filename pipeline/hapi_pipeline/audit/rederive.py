"""Audit layer B — re-derive stored values from the original sources.

StatCan: the full table is downloaded again (WDS getFullTableDownloadCSV) and
filtered with audit/spec.py — exact member names written from the published
table, not the connector code. Every stored observation of a spec'd indicator is
compared. A difference is classified:
  * filter_suspect — the stored value equals another member's value in the same
    GEO and year (the connector may have selected the wrong row);
  * revised        — otherwise (the source changed since the payload was retrieved).
Unit (UOM) and scaling (SCALAR_FACTOR) of every selected row are checked.

NS Open Data: the archived payload is the whole dataset (no pre-filter), so the
values are re-derived offline from those exact bytes by independent code.
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from collections import defaultdict

from ..ingest.base import open_url
from . import spec

WDS = "https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{pid}/en"


def fetch_statcan(pid: str) -> list[dict]:
    with open_url(WDS.format(pid=pid), timeout=60) as r:
        url = json.loads(r.read().decode("utf-8"))["object"]
    with open_url(url, timeout=300) as r:
        zbytes = r.read()
    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".csv") and "MetaData" not in n)
        text = zf.read(name).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text)))


def _num(v: str) -> float | None:
    v = (v or "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def _stored(cur, code: str) -> dict[tuple[str, int], float]:
    """(jurisdiction, year) -> authoritative stored value."""
    cur.execute(
        """SELECT jcode, yr, value FROM (
             SELECT j.code AS jcode, extract(year FROM lower(o.period))::int AS yr, o.value,
                    row_number() OVER (PARTITION BY o.jurisdiction_id, o.period
                                       ORDER BY (dv.source_version LIKE 'fixture:%%'),
                                                dv.id DESC) AS rn
               FROM observation o
               JOIN indicator i ON i.id = o.indicator_id
               JOIN jurisdiction j ON j.id = o.jurisdiction_id
               JOIN dataset_version dv ON dv.id = o.dataset_version_id
              WHERE i.code = %s) x
           WHERE rn = 1 AND value IS NOT NULL""", (code,))
    return {(j, int(y)): float(v) for j, y, v in cur.fetchall()}


def _check_members(rows: list[dict], where: dict) -> list[str]:
    """Spec members that do not exist in the table, with candidates."""
    problems = []
    for col, member in where.items():
        if rows and col not in rows[0]:
            problems.append(f"column '{col}' not in table (has {list(rows[0])[:12]})")
            continue
        members = {r[col] for r in rows}
        if member not in members:
            words = [w for w in member.lower().replace(",", " ").split() if len(w) > 3]
            cands = sorted(m for m in members if any(w in m.lower() for w in words))[:12]
            problems.append(f"'{col}' has no member '{member}'; candidates: {cands}")
    return problems


def statcan(conn, tables: dict[str, list[dict]] | None = None) -> dict:
    """Compare every stored value of each spec'd StatCan indicator with the live table."""
    tables = tables if tables is not None else {}
    results = []
    with conn.cursor() as cur:
        for code, s in spec.STATCAN.items():
            if s["pid"] not in tables:
                tables[s["pid"]] = fetch_statcan(s["pid"])
            geo = spec.geo_map(s["pid"])
            rows = [r for r in tables[s["pid"]] if r.get("GEO") in geo]
            problems = _check_members(rows, s["where"])
            if problems:
                results.append({"indicator": code, "pid": s["pid"], "spec_error": problems})
                continue
            picked = defaultdict(list)
            for r in rows:
                if all(r.get(c) == m for c, m in s["where"].items()):
                    picked[(geo[r["GEO"]], int(r["REF_DATE"][:4]))].append(r)
            # every row of the same GEO/year, for classifying a mismatch
            same_cell = defaultdict(list)
            for r in rows:
                same_cell[(geo[r["GEO"]], int(r["REF_DATE"][:4]))].append(r)
            checks = []
            for key, stored in sorted(_stored(cur, code).items()):
                cand = picked.get(key, [])
                item = {"key": list(key), "stored": stored}
                if len(cand) != 1:
                    item["status"] = "ambiguous" if cand else "absent_upstream"
                    item["n_rows"] = len(cand)
                    checks.append(item)
                    continue
                r = cand[0]
                item["upstream"] = _num(r["VALUE"])
                item["uom"], item["scalar"] = r.get("UOM"), (r.get("SCALAR_FACTOR") or "").strip()
                unit_ok = item["uom"] == s["uom"] and item["scalar"] == "units"
                if item["upstream"] is not None and abs(item["upstream"] - stored) < 1e-9:
                    item["status"] = "match" if unit_ok else "match_unit_flag"
                else:
                    others = [{c: o.get(c) for c in s["where"]} for o in same_cell[key]
                              if o is not r and _num(o["VALUE"]) is not None
                              and abs(_num(o["VALUE"]) - stored) < 1e-9]
                    item["status"] = "filter_suspect" if others else "revised"
                    if others:
                        item["matches_member"] = others[:3]
                checks.append(item)
            national = next(k for k, v in geo.items() if v == "CA")
            results.append({"indicator": code, "pid": s["pid"], "national_geo": national,
                            "checks": checks})
    return {"indicators": results, "tables": sorted(tables)}


def per_capita(conn, statcan_result: dict) -> list[dict]:
    """Re-derive per-1,000 values from the two upstream counts and compare with the
    values HAPI scored (hapi_score inputs)."""
    up = {r["indicator"]: {tuple(c["key"]): c.get("upstream") for c in r.get("checks", [])}
          for r in statcan_result["indicators"]}
    out = []
    with conn.cursor() as cur:
        for code, denom in spec.PER_CAPITA.items():
            cur.execute(
                """SELECT j.code, extract(year FROM h.period)::int, x->>'value'
                     FROM hapi_score h JOIN jurisdiction j ON j.id = h.jurisdiction_id,
                          jsonb_array_elements(h.inputs->'indicators') x
                    WHERE x->>'code' = %s""", (code,))
            for jcode, year, value in cur.fetchall():
                num = up.get(code, {}).get((jcode, int(year)))
                den = up.get(denom, {}).get((jcode, int(year)))
                derived = None if not (num and den) else num / den * 1000
                out.append({"indicator": code, "key": [jcode, int(year)],
                            "scored": float(value),
                            "rederived": None if derived is None else round(derived, 3),
                            "status": "no_same_year_denominator" if derived is None else
                            ("match" if abs(derived - float(value)) < 0.0015 else "differs")})
    return out


def _payload(cur, connector_source: str) -> bytes:
    cur.execute(
        """SELECT rp.content FROM dataset_version dv
             JOIN datasource ds ON ds.id = dv.datasource_id
             JOIN raw_payload rp ON rp.checksum = dv.checksum
            WHERE ds.name = %s
         ORDER BY (dv.source_version LIKE 'fixture:%%'), dv.id DESC LIMIT 1""",
        (connector_source,))
    row = cur.fetchone()
    return bytes(row[0]) if row else b""


def ns_waitlist(conn) -> dict:
    """Annual mean of the weekly total waiting for initial placement, by calendar
    year of the report date — from the indicator's definition."""
    from ..ingest.ns_ltc_waitlist import NSLTCWaitlistConnector
    with conn.cursor() as cur:
        rows = json.loads(_payload(cur, NSLTCWaitlistConnector.source.name) or b"[]")
        stored = _stored(cur, "care_access.ltc_waitlist_ns")
    by_year = defaultdict(list)
    fields = sorted({k for r in rows for k in r})
    for r in rows:
        v = _num(r.get("total_waiting_for_initial_placement", ""))
        if v is not None and r.get("date"):
            by_year[int(r["date"][:4])].append(v)
    checks = []
    for (j, y), s in sorted(stored.items()):
        vals = by_year.get(y)
        mean = sum(vals) / len(vals) if vals else None
        checks.append({"key": [j, y], "stored": s,
                       "rederived": None if mean is None else round(mean, 4),
                       "n_reports": len(vals or []),
                       "status": "match" if mean is not None and abs(mean - s) < 0.05
                       else "differs"})
    return {"indicator": "care_access.ltc_waitlist_ns", "fields": fields, "checks": checks}


def ns_beds(conn) -> dict:
    """Total beds per the definition ("long-term-care / residential-care beds"),
    under two readings, compared with the stored count."""
    from ..ingest.ns_ltc_facilities import NSLTCFacilitiesConnector
    with conn.cursor() as cur:
        rows = json.loads(_payload(cur, NSLTCFacilitiesConnector.source.name) or b"[]")
        stored = _stored(cur, "care_access.ltc_beds_per_1k_65plus")
    fields = sorted({k for r in rows for k in r})
    bed_fields = [f for f in fields if f.endswith("beds")]
    sums = {f: sum(_num(r.get(f, "")) or 0 for r in rows) for f in bed_fields}
    nh = [f for f in bed_fields if f.startswith("nursing_home") and "respite" not in f]
    readings = {
        "nursing-home permanent beds": sum(sums[f] for f in nh),
        "all bed columns (NH + respite + RCF)": sum(sums.values()),
    }
    checks = [{"key": [j, y], "stored": s,
               "matches_reading": [k for k, v in readings.items() if abs(v - s) < 1e-9]}
              for (j, y), s in sorted(stored.items())]
    return {"indicator": "care_access.ltc_beds_per_1k_65plus", "bed_fields": sums,
            "readings": readings, "checks": checks}
