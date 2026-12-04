"""Audit layer A — lineage integrity, for every observation.

For each stored observation: its dataset version's checksum must equal the
SHA-256 of the archived payload bytes, and parsing those bytes again must yield
the stored value for the same indicator, jurisdiction and period. This checks
the archive and the load path end to end; it is not independent of the parser
(layer B is).
"""
from __future__ import annotations

import hashlib
from collections import Counter

from ..ingest.base import RawPayload
from ..ingest.registry import all_connectors


def run(conn) -> dict:
    by_source = {c.source.name: c for c in all_connectors()}
    counts: Counter = Counter()
    failures: list[dict] = []
    with conn.cursor() as cur:
        cur.execute(
            """SELECT dv.id, ds.name, dv.checksum, dv.source_version, rp.content
                 FROM dataset_version dv
                 JOIN datasource ds ON ds.id = dv.datasource_id
            LEFT JOIN raw_payload rp ON rp.checksum = dv.checksum""")
        versions = cur.fetchall()
        for dv_id, source, checksum, sv, content in versions:
            cur.execute(
                """SELECT i.code, j.code, lower(o.period)::text, upper(o.period)::text, o.value
                     FROM observation o
                     JOIN indicator i ON i.id = o.indicator_id
                     JOIN jurisdiction j ON j.id = o.jurisdiction_id
                    WHERE o.dataset_version_id = %s""", (dv_id,))
            obs = cur.fetchall()
            if content is None:
                counts["no_archive"] += len(obs)
                failures.append({"source": source, "problem": "payload not archived",
                                 "observations": len(obs)})
                continue
            content = bytes(content)
            if hashlib.sha256(content).hexdigest() != checksum:
                counts["checksum_mismatch"] += len(obs)
                failures.append({"source": source, "problem": "checksum mismatch"})
                continue
            parsed = {}
            for r in by_source[source].parse(RawPayload(content=content, source_version=sv)):
                parsed[(r.indicator_code, r.jurisdiction_code, r.period_start)] = r.value
            for code, jur, start, _end, value in obs:
                key = (code, jur, start)
                if key not in parsed:
                    counts["not_reproduced"] += 1
                    failures.append({"source": source, "key": key, "problem": "not in re-parse"})
                    continue
                again = parsed[key]
                same = (value is None and again is None) or (
                    value is not None and again is not None
                    and abs(float(value) - float(again)) < 1e-9)
                if same:
                    counts["ok"] += 1
                else:
                    counts["value_differs"] += 1
                    failures.append({"source": source, "key": key, "stored": float(value),
                                     "reparsed": again, "problem": "value differs"})
    return {"observations": sum(counts.values()), "counts": dict(counts),
            "versions": len(versions), "failures": failures}
