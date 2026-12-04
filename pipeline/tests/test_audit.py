"""Provenance audit layer B: exact-member selection and mismatch classification."""
from hapi_pipeline.audit import rederive, spec

CODE = "health.life_expectancy_65"


def _row(geo, year, age, sex, char, value, uom="Years"):
    return {"GEO": geo, "REF_DATE": str(year), "Age group": age, "Sex": sex,
            "Characteristics": char, "VALUE": str(value), "UOM": uom, "SCALAR_FACTOR": "units"}


class FakeCursor:
    def __init__(self, stored):
        self.stored, self.rows = stored, []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, _sql, params=()):
        self.rows = self.stored.get(params[0], []) if params else []

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, stored):
        self.stored = stored

    def cursor(self):
        return FakeCursor(self.stored)


def _run(stored, rows, monkeypatch):
    monkeypatch.setattr(spec, "STATCAN", {CODE: spec.STATCAN[CODE]})
    out = rederive.statcan(FakeConn({CODE: stored}), tables={"13100389": rows})
    return {tuple(c["key"]): c for c in out["indicators"][0]["checks"]}


TABLE = [
    _row("Canada", 2020, "At age 65", "Both sexes", "Life expectancy", 21.0),
    _row("Canada", 2020, "At age 65", "Females", "Life expectancy", 22.3),
    _row("Nova Scotia", 2020, "At age 65", "Both sexes", "Life expectancy", 20.4),
    _row("Nova Scotia", 2021, "At age 65", "Both sexes", "Life expectancy", 20.6),
]


def test_match_revised_and_filter_suspect(monkeypatch):
    stored = [("CA", 2020, 21.0),        # match
              ("CA-NS", 2020, 20.5),     # differs, equals no other member -> revised
              ("CA-NS", 2021, 20.6)]     # match
    checks = _run(stored, TABLE, monkeypatch)
    assert checks[("CA", 2020)]["status"] == "match"
    assert checks[("CA-NS", 2020)]["status"] == "revised"
    assert checks[("CA-NS", 2021)]["status"] == "match"


def test_stored_value_of_another_member_is_a_filter_suspect(monkeypatch):
    checks = _run([("CA", 2020, 22.3)], TABLE, monkeypatch)   # the Females row
    assert checks[("CA", 2020)]["status"] == "filter_suspect"
    assert checks[("CA", 2020)]["matches_member"][0]["Sex"] == "Females"


def test_unit_flag(monkeypatch):
    rows = [_row("Canada", 2020, "At age 65", "Both sexes", "Life expectancy", 21.0, uom="Months")]
    assert _run([("CA", 2020, 21.0)], rows, monkeypatch)[("CA", 2020)]["status"] == "match_unit_flag"


def test_missing_spec_member_lists_candidates(monkeypatch):
    rows = [_row("Canada", 2020, "At age 65", "Both sexes", "Life expectancy (years)", 21.0)]
    monkeypatch.setattr(spec, "STATCAN", {CODE: spec.STATCAN[CODE]})
    out = rederive.statcan(FakeConn({CODE: []}), tables={"13100389": rows})
    err = out["indicators"][0]["spec_error"][0]
    assert "no member 'Life expectancy'" in err and "Life expectancy (years)" in err
