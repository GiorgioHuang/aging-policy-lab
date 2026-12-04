"""Failure-behaviour tests (Paper 1, design evaluation).

Each scenario puts the system in a state, injects one fault, and records what
the system did next to what it is specified to do. Runs against a real, migrated
and seeded Postgres (DATABASE_URL), using a synthetic connector with its own
source and indicator names, so no real source or data is touched; the assistant
scenarios use a stand-in model client (no API calls).

    hapi fault-tests --out DIR      # writes fault-tests.md / .json; exit 1 on any failure
"""
from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from .ingest.base import (Connector, DataSourceSpec, IndicatorSpec, ObservationRecord,
                          RawPayload)

# ── synthetic connector ──────────────────────────────────────────────────────


class FaultConnector(Connector):
    """In-memory source: payload = JSON list of {jur, year, count, share}."""

    def __init__(self, tag: str, *, live: bytes | None = None, fixture: bytes = b"[]",
                 live_fails: bool = False, parser_version: str = "1"):
        self.name = f"fault_{tag}"
        self.fixture_name = f"fault_{tag}.json"
        self.parser_version = parser_version
        self.count_code, self.share_code = f"fault.{tag}.count", f"fault.{tag}.share"
        self.source = DataSourceSpec(
            name=f"Fault test source {tag} (synthetic)", publisher="test", url="about:blank",
            access_method="api", licence="test data", update_frequency="never")
        self.indicators = [
            IndicatorSpec(self.count_code, "demography", "test count", "synthetic",
                          "synthetic", "people (count)"),
            IndicatorSpec(self.share_code, "demography", "test share", "synthetic",
                          "synthetic", "% of persons"),
        ]
        self._live, self._fixture, self._fails = live, fixture, live_fails

    def fetch_live(self) -> RawPayload:
        if self._fails or self._live is None:
            raise OSError("simulated outage: connection refused")
        return RawPayload(content=self._live, source_version=f"live:{self.name}")

    def extract(self, live: bool = False, capture: bool = True) -> RawPayload:
        if live:
            return self.fetch_live()
        return RawPayload(content=self._fixture, source_version=f"fixture:{self.fixture_name}")

    def parse(self, payload: RawPayload) -> list[ObservationRecord]:
        rows = json.loads(payload.content)  # malformed bytes raise here, before any write
        out = []
        for r in rows:
            y = r["year"]
            for code, key in ((self.count_code, "count"), (self.share_code, "share")):
                if key in r:
                    out.append(ObservationRecord(code, r["jur"], f"{y}-01-01", f"{y}-12-31",
                                                 r[key]))
        return out


def _payload(rows: list[dict]) -> bytes:
    return json.dumps(rows, sort_keys=True).encode()


BASE = [{"jur": "CA-NS", "year": 2023, "count": 100.0, "share": 40.0},
        {"jur": "CA-NS", "year": 2024, "count": 110.0, "share": 42.0}]

# ── helpers ──────────────────────────────────────────────────────────────────


def _q(conn, sql: str, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _versions(conn, c: FaultConnector) -> int:
    return _q(conn, """SELECT count(*) FROM dataset_version dv JOIN datasource ds
                        ON ds.id = dv.datasource_id WHERE ds.name = %s""", (c.source.name,))[0][0]


def _observations(conn, code: str) -> int:
    return _q(conn, """SELECT count(*) FROM observation o JOIN indicator i
                        ON i.id = o.indicator_id WHERE i.code = %s""", (code,))[0][0]


def _authoritative(conn, code: str, year: int):
    from .analytics.descriptive import _raw_series
    with conn.cursor() as cur:
        return dict((d.year, v) for d, v in _raw_series(cur, code, "CA-NS")).get(year)


@dataclass
class Result:
    id: str
    group: str
    scenario: str
    expected: str
    observed: str
    passed: bool


# ── scenarios ────────────────────────────────────────────────────────────────


def f01_duplicate_import(conn):
    from .loader import ingest
    c = FaultConnector("dup", live=_payload(BASE))
    a, b = ingest(c, live=True), ingest(c, live=True)
    v, n = _versions(conn, c), _observations(conn, c.count_code)
    ok = a.created_version and b.no_op and v == 1 and n == 2
    return ("Ingestion", "Same payload imported twice",
            "second import is a no-op: one dataset version, no duplicate observations",
            f"first created={a.created_version}, second no_op={b.no_op}; "
            f"{v} version(s), {n} count observation(s)", ok)


def f02_source_revision(conn):
    from .loader import ingest
    revised = [dict(BASE[0]), dict(BASE[1], count=115.0)]
    c = FaultConnector("rev", live=_payload(BASE))
    ingest(c, live=True)
    c._live = _payload(revised)
    r = ingest(c, live=True)
    v, n = _versions(conn, c), _observations(conn, c.count_code)
    auth = _authoritative(conn, c.count_code, 2024)
    old = _q(conn, """SELECT count(*) FROM observation o JOIN indicator i ON i.id = o.indicator_id
                       WHERE i.code = %s AND o.value = 110""", (c.count_code,))[0][0]
    ok = r.created_version and v == 2 and n == 4 and auth == 115.0 and old == 1
    return ("Ingestion", "Upstream revises a published value (110 → 115)",
            "new dataset version; old observation kept (append-only); the revised value "
            "becomes authoritative",
            f"{v} versions, {n} count observations, superseded 110 kept={old == 1}, "
            f"authoritative 2024 = {auth}", ok)


def f03_parser_change(conn):
    from .loader import ingest
    c = FaultConnector("parser", live=_payload(BASE))
    ingest(c, live=True)
    c.parser_version = "2"
    r = ingest(c, live=True)
    v = _versions(conn, c)
    ok = r.created_version and v == 2
    return ("Ingestion", "Same payload, changed parser (parser_version 1 → 2)",
            "re-loaded as a new, traceable dataset version (not skipped as unchanged)",
            f"created={r.created_version}; {v} versions", ok)


def f04_source_outage(conn):
    from .loader import ingest
    live = [dict(BASE[0], count=100.0)]
    stale = [dict(BASE[0], count=90.0)]
    c = FaultConnector("outage", live=_payload(live), fixture=_payload(stale))
    ingest(c, live=True)
    c._fails = True
    r = ingest(c, live=True)
    auth = _authoritative(conn, c.count_code, 2023)
    rc = _cli_ingest_strict(c)
    ok = (r.fell_back and auth == 100.0 and rc == 2
          and any("live fetch failed" in i for i in r.issues))
    return ("Ingestion", "Live source unavailable after a successful live load",
            "falls back to the vendored fixture and reports it; `ingest --live --strict` "
            "exits 2; the earlier live value stays authoritative over the newer fixture",
            f"fell_back={r.fell_back}; issue logged={bool(r.issues)}; strict exit {rc}; "
            f"authoritative 2023 = {auth} (fixture had 90)", ok)


def _cli_ingest_strict(c: FaultConnector) -> int:
    """Run the real CLI (`ingest --source … --live --strict`) on the connector."""
    import contextlib
    import io

    from . import cli
    from .ingest import registry
    saved = registry.get_connector
    registry.get_connector = lambda name: c if name == c.name else saved(name)
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return cli.main(["ingest", "--source", c.name, "--live", "--strict"])
    finally:
        registry.get_connector = saved


def f05_malformed_payload(conn):
    from .loader import ingest
    c = FaultConnector("malformed", live=b'[{"jur": "CA-NS", "year": 2024, "count": ')
    try:
        ingest(c, live=True)
        raised = None
    except Exception as e:  # noqa: BLE001
        raised = type(e).__name__
    v = _versions(conn, c)
    ok = raised is not None and v == 0
    return ("Ingestion", "Truncated / malformed payload",
            "the connector fails before any write; nothing is loaded for that source "
            "(the CLI reports it and continues with the other sources, exit 1)",
            f"raised {raised}; {v} dataset versions written", ok)


def f06_quality_quarantine(conn):
    from .loader import ingest
    rows = [{"jur": "CA-NS", "year": 2020, "count": -5.0},
            {"jur": "CA-NS", "year": 2021, "share": 140.0},
            {"jur": "CA-NS", "year": 2022, "count": None},
            {"jur": "XX", "year": 2023, "count": 7.0},
            {"jur": "CA-NS", "year": 2024, "count": 12.0}]
    c = FaultConnector("quality", live=_payload(rows))
    r = ingest(c, live=True)
    flags = _q(conn, """SELECT o.value, o.quality_flag FROM observation o JOIN indicator i
                         ON i.id = o.indicator_id WHERE i.code = %s ORDER BY o.period""",
               (c.count_code,))
    loaded = [(None if v is None else float(v), f) for v, f in flags]
    issues = " | ".join(r.issues)
    ok = (loaded == [(None, "suppressed"), (12.0, "ok")] and "< 0" in issues
          and "> 100%" in issues and "unknown jurisdiction" in issues)
    return ("Ingestion", "Invalid values: negative count, share > 100%, suppressed, "
            "unknown jurisdiction",
            "invalid rows quarantined with a reported issue; suppressed kept as NULL "
            "flagged 'suppressed'; nothing dropped silently",
            f"loaded {loaded}; {len(r.issues)} issues reported", ok)


def f07_denominator_gap(_conn):
    from .indicators import percapita
    series = [(2019, 200_000.0), (2020, 205_000.0)]
    before = percapita.apply(10_000.0, {"scale": 1000}, series, 2015)
    far = percapita.apply(10_000.0, {"scale": 1000}, series, 2024)
    near = percapita.apply(10_000.0, {"scale": 1000}, series, 2022)
    ok = before[0] is None and far[0] is None and near[2] == 2020
    return ("Ingestion", "Per-capita value with no population for its year",
            "no value (never divided by a later year's population; carry-forward ≤ 2 years, "
            "and the year used is recorded)",
            f"2015 → {before[0]}; 2024 → {far[0]}; 2022 → uses {near[2]}", ok)


def _snapshot_copy(tmp: Path) -> Path:
    """A one-file snapshot of the population fixture, as `snapshot export` writes."""
    import hashlib

    from .ingest.registry import get_connector
    c = get_connector("statcan_wds")
    data = c.fixture_path.read_bytes()
    (tmp / "statcan_wds.csv").write_bytes(data)
    (tmp / "manifest.json").write_text(json.dumps({"payloads": [{
        "connector": "statcan_wds", "file": "statcan_wds.csv",
        "sha256": hashlib.sha256(data).hexdigest(), "parser_version": c.parser_version,
        "source_version": f"fixture:{c.fixture_name}"}]}))
    from .snapshot import export_curated
    export_curated(tmp)
    return tmp


def f08_reproduce_refusals(conn):
    from .snapshot import ReproduceError, reproduce, verify
    seen = {}
    tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "s").mkdir()
        snap = _snapshot_copy(tmp / "s")
        try:
            reproduce(snap, tmp / "out")
            seen["non-empty DB"] = "accepted"
        except ReproduceError:
            seen["non-empty DB"] = "refused"
        (snap / "statcan_wds.csv").write_bytes(b"tampered")
        try:
            verify(snap)
            seen["tampered payload"] = "accepted"
        except ReproduceError:
            seen["tampered payload"] = "refused"
        (tmp / "p").mkdir()
        snap = _snapshot_copy(tmp / "p")
        m = json.loads((snap / "manifest.json").read_text())
        m["payloads"][0]["parser_version"] = "0"
        (snap / "manifest.json").write_text(json.dumps(m))
        try:
            verify(snap)
            seen["parser drift"] = "accepted"
        except ReproduceError:
            seen["parser drift"] = "refused"
        m["payloads"].append({"connector": "statcan_hale", "missing": True, "note": "absent"})
        m["payloads"][0]["parser_version"] = "2"
        (snap / "manifest.json").write_text(json.dumps(m))
        try:
            verify(snap)
            seen["missing source"] = "accepted"
        except ReproduceError:
            seen["missing source"] = "refused"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = set(seen.values()) == {"refused"} and len(seen) == 4
    return ("Reproduction", "Reproduce into a non-empty DB; tampered payload; parser drift; "
            "source missing from snapshot",
            "each refused with a named reason; nothing loaded",
            "; ".join(f"{k}: {v}" for k, v in seen.items()), ok)


def f09_its_thin_data(_conn):
    from .analytics import its
    series = [(date(2015 + i, 1, 1), 50.0 + i) for i in range(10)]
    r = its.interrupted_time_series(series, date(2023, 1, 1))  # 8 pre / 2 post
    ok = r["status"] == "insufficient_data" and "level_change" not in r
    return ("Analytics", "Interrupted time series with 2 post-intervention points",
            "refuses: status insufficient_data, no coefficients reported",
            f"status {r['status']}; coefficients reported: {'level_change' in r}", ok)


class _FakeModel:
    """Stands in for the Anthropic client: returns a fixed draft or a refusal."""

    def __init__(self, text: str | None):
        self.calls = 0
        self.messages = SimpleNamespace(create=self._create)
        self._text = text

    def _create(self, **kw):
        self.last_request = kw
        self.calls += 1
        if self._text is None:
            return SimpleNamespace(stop_reason="refusal", content=[])
        return SimpleNamespace(stop_reason="end_turn",
                               content=[SimpleNamespace(type="text", text=self._text)])


def _with_policies(conn) -> None:
    from .policies.loader import load_policies
    if not _q(conn, "SELECT count(*) FROM policy")[0][0]:
        load_policies(conn)


TOPIC = "dementia care"


def _first_cite(conn) -> str:
    from .ai.assistant import build_evidence_pack
    return build_evidence_pack(conn, TOPIC)["policies"][0]["cite"]


def f10_invalid_citation(conn):
    from .ai.assistant import research
    _with_policies(conn)
    m = _FakeModel(f"Nova Scotia funds dementia care for older adults across the province "
                   f"[{_first_cite(conn)}]. A study found the program halved admissions [L999].")
    r = research(conn, TOPIC, client=m)
    ok = r["status"] == "blocked" and r["draft"] is None and "L999" in r["validation"]["unresolved"]
    return ("Assistant", "Draft cites an id that is not in the evidence pack ([L999])",
            "draft withheld (blocked); the unresolved id is reported",
            f"status {r['status']}; draft returned={r['draft'] is not None}; "
            f"unresolved {r['validation']['unresolved']}", ok)


def f11_uncited_claim(conn):
    from .ai.assistant import research
    _with_policies(conn)
    m = _FakeModel(f"Nova Scotia funds dementia care for older adults across the province "
                   f"[{_first_cite(conn)}]. Waitlists for long-term care doubled in every region "
                   f"after 2020.")
    r = research(conn, TOPIC, client=m)
    v = r["validation"]
    ok = r["status"] == "flagged" and r["draft"] and len(v["uncited"]) == 1
    return ("Assistant", "Draft makes a substantive claim without a citation",
            "draft shown, flagged; the uncited sentence is listed",
            f"status {r['status']}; uncited listed: {len(v['uncited'])}", ok)


def f12_empty_pack(conn):
    from .ai.assistant import research
    m = _FakeModel("anything")
    r = research(conn, "zzqx nonexistent topic", client=m)
    ok = r["status"] == "empty_pack" and m.calls == 0 and r["draft"] is None
    return ("Assistant", "Topic with no matching evidence (empty pack)",
            "no draft; the model is not called",
            f"status {r['status']}; model calls {m.calls}", ok)


def f13_model_refusal(conn):
    from .ai.assistant import research
    _with_policies(conn)
    r = research(conn, TOPIC, client=_FakeModel(None))
    ok = r["status"] == "refusal" and r["draft"] is None
    return ("Assistant", "Model declines to answer",
            "no draft; reported as refusal (no crash, nothing shown as a draft)",
            f"status {r['status']}; draft returned={r['draft'] is not None}", ok)


def f14_unsupported_claim(conn):
    from .ai.assistant import research
    _with_policies(conn)
    m = _FakeModel(f"This dementia program reduced falls among Nova Scotia seniors by a third "
                   f"[{_first_cite(conn)}].")
    r = research(conn, TOPIC, client=m)
    ok = r["status"] == "ok"  # documented limitation: support is not checked
    return ("Assistant", "KNOWN LIMIT — valid id cited for a claim the item does not make",
            "passes the citation check (support is NOT checked automatically; measured in "
            "the assistant evaluation)",
            f"status {r['status']}", ok)


SCENARIOS = [f01_duplicate_import, f02_source_revision, f03_parser_change, f04_source_outage,
             f05_malformed_payload, f06_quality_quarantine, f07_denominator_gap,
             f08_reproduce_refusals, f09_its_thin_data, f10_invalid_citation,
             f11_uncited_claim, f12_empty_pack, f13_model_refusal, f14_unsupported_claim]


def run_all(conn) -> list[Result]:
    out = []
    for i, fn in enumerate(SCENARIOS, 1):
        try:
            group, scenario, expected, observed, ok = fn(conn)
        except Exception as e:  # noqa: BLE001 — an unexpected error is a failed scenario
            group, scenario, expected = "?", fn.__name__, "(scenario raised)"
            observed, ok = f"{type(e).__name__}: {e}", False
        out.append(Result(f"F{i:02d}", group, scenario, expected, observed, bool(ok)))
    return out


def render(results: list[Result]) -> str:
    n = sum(r.passed for r in results)
    lines = [f"# Failure-behaviour tests — {n}/{len(results)} behave as specified", "",
             "| ID | Group | Fault injected | Specified behaviour | Observed | OK |",
             "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r.id} | {r.group} | {r.scenario} | {r.expected} | {r.observed} | "
                     f"{'✓' if r.passed else '✗'} |")
    return "\n".join(lines) + "\n"
