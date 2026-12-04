"""Frozen data snapshots and one-command reproduction of Paper 1's numbers.

A snapshot is the exact payload bytes each connector's authoritative dataset
version was loaded from (the latest live version, else the vendored fixture),
plus a manifest: source, licence, retrieval time, SHA-256, parser version.
The curated inputs (policy library, literature) are frozen with it
(`curated/`, listed with their SHA-256 in `curated.json`), so a later change to
the repository's seed files cannot change a reproduction.

    hapi snapshot export --out DIR      # from a populated DB (raw_payload, 0012)
    hapi reproduce --snapshot DIR --out OUT
                                        # into an EMPTY DB: verify checksums,
                                        # load only the snapshot (no network, no
                                        # fixtures), seed, score, analyze, and
                                        # write paper-tables.md + checksums

Anyone with the repository at the recorded commit, the snapshot and a Postgres
can regenerate the paper's tables and compare them byte for byte.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .ingest.base import RawPayload
from .ingest.registry import all_connectors

MANIFEST = "manifest.json"
CURATED = "curated.json"


def _curated_sources() -> dict[str, Path]:
    from .literature.loader import SEED_PATH as LITERATURE
    from .policies.loader import SEED_PATH as POLICIES
    return {"policies": POLICIES, "literature": LITERATURE}


def export_curated(out_dir: Path) -> dict:
    """Freeze the curated inputs (as loaded by this code) next to the payloads."""
    (out_dir / "curated").mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, src in _curated_sources().items():
        data = src.read_bytes()
        rel = f"curated/{name}.json"
        (out_dir / rel).write_bytes(data)
        entries[name] = {"file": rel, "sha256": _sha256(data), "bytes": len(data)}
    (out_dir / CURATED).write_text(json.dumps(entries, indent=2) + "\n")
    return entries


def verify_curated(snapshot_dir: Path) -> dict[str, Path]:
    """The frozen curated inputs, checked against curated.json."""
    path = snapshot_dir / CURATED
    if not path.exists():
        raise ReproduceError(f"{CURATED} missing: the snapshot does not freeze the policy "
                             "library and literature")
    entries = json.loads(path.read_text())
    out, problems = {}, []
    for name in _curated_sources():
        e = entries.get(name)
        if e is None:
            problems.append(f"curated {name}: not in snapshot")
            continue
        f = snapshot_dir / e["file"]
        if not f.exists() or _sha256(f.read_bytes()) != e["sha256"]:
            problems.append(f"curated {name}: SHA-256 mismatch for {e['file']}")
            continue
        out[name] = f
    if problems:
        raise ReproduceError("; ".join(problems))
    return out


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ext(content: bytes, content_type: str | None) -> str:
    ct = (content_type or "").lower()
    if "json" in ct or content.lstrip()[:1] in (b"[", b"{"):
        return "json"
    return "csv"


def export(conn, out_dir: Path) -> dict:
    """Write each connector's authoritative payload + a manifest to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    by_source = {c.source.name: c for c in all_connectors()}
    entries = []
    with conn.cursor() as cur:
        for source_name, connector in sorted(by_source.items(), key=lambda kv: kv[1].name):
            cur.execute(
                """SELECT dv.source_version, dv.retrieved_at, dv.checksum, dv.parser_version,
                          rp.content, rp.content_type, ds.url, ds.licence
                     FROM dataset_version dv
                     JOIN datasource ds ON ds.id = dv.datasource_id
                     JOIN raw_payload rp ON rp.checksum = dv.checksum
                    WHERE ds.name = %s
                 ORDER BY (dv.source_version LIKE 'fixture:%%') ASC, dv.id DESC
                    LIMIT 1""",
                (source_name,),
            )
            row = cur.fetchone()
            if row is None:
                entries.append({"connector": connector.name, "missing": True,
                                "note": "no archived payload (ingest after migration 0012)"})
                continue
            sv, retrieved, checksum, parser_v, content, ctype, url, licence = row
            content = bytes(content)
            assert _sha256(content) == checksum, f"{connector.name}: archive corrupt"
            fname = f"{connector.name}.{_ext(content, ctype)}"
            (out_dir / fname).write_bytes(content)
            entries.append({
                "connector": connector.name,
                "file": fname,
                "sha256": checksum,
                "bytes": len(content),
                "source": source_name,
                "url": url,
                "licence": licence,
                "source_version": sv,
                "retrieved_at": retrieved.astimezone(timezone.utc).isoformat(),
                "parser_version": parser_v,
                "kind": "fixture" if sv.startswith("fixture:") else "live",
            })
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code_commit": _git_commit(),
        "payloads": entries,
    }
    (out_dir / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    export_curated(out_dir)
    return manifest


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


class ReproduceError(RuntimeError):
    pass


def verify(snapshot_dir: Path, *, allow_parser_drift: bool = False) -> list[dict]:
    """Check every payload against the manifest; return the loadable entries."""
    manifest = json.loads((snapshot_dir / MANIFEST).read_text())
    connectors = {c.name: c for c in all_connectors()}
    problems, ok = [], []
    for e in manifest["payloads"]:
        if e.get("missing"):
            problems.append(f"{e['connector']}: not in snapshot ({e.get('note')})")
            continue
        data = (snapshot_dir / e["file"]).read_bytes()
        if _sha256(data) != e["sha256"]:
            problems.append(f"{e['connector']}: SHA-256 mismatch for {e['file']}")
            continue
        c = connectors.get(e["connector"])
        if c is None:
            problems.append(f"{e['connector']}: no such connector in this code")
            continue
        if c.parser_version != e["parser_version"] and not allow_parser_drift:
            problems.append(f"{e['connector']}: parser {c.parser_version} != snapshot "
                            f"{e['parser_version']} (check out the snapshot's code_commit)")
            continue
        ok.append(e)
    if problems:
        raise ReproduceError("; ".join(problems))
    return ok


def reproduce(snapshot_dir: Path, out_dir: Path, *, allow_parser_drift: bool = False) -> dict:
    """Rebuild the paper's numbers from a snapshot into an empty database."""
    from .analytics.runner import run_analyses
    from .db import connect
    from .indicators.engine import compute_hapi
    from .literature.loader import load_literature
    from .loader import ingest
    from .paper import render
    from .policies.loader import load_policies

    entries = verify(snapshot_dir, allow_parser_drift=allow_parser_drift)
    curated = verify_curated(snapshot_dir)
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT (SELECT count(*) FROM observation) + (SELECT count(*) FROM policy)")
        if cur.fetchone()[0]:
            raise ReproduceError("database is not empty — reproduce needs a fresh, migrated DB")

    connectors = {c.name: c for c in all_connectors()}
    loads = []
    for e in entries:
        payload = RawPayload(content=(snapshot_dir / e["file"]).read_bytes(),
                             source_version=e["source_version"])
        res = ingest(connectors[e["connector"]], payload=payload)
        loads.append({"connector": e["connector"], "observations": res.observations_loaded,
                      "issues": res.issues})
    with connect() as conn:
        load_literature(conn, path=curated["literature"])
        load_policies(conn, path=curated["policies"])
        compute_hapi(conn)
        run_analyses(conn)
        tables = render(conn)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "paper-tables.md").write_text(tables)
    report = {
        "snapshot_manifest_sha256": _sha256((snapshot_dir / MANIFEST).read_bytes()),
        "curated_sha256": _sha256((snapshot_dir / CURATED).read_bytes()),
        "code_commit": _git_commit(),
        "paper_tables_sha256": _sha256(tables.encode("utf-8")),
        "loads": loads,
    }
    (out_dir / "reproduce.json").write_text(json.dumps(report, indent=2) + "\n")
    return report
