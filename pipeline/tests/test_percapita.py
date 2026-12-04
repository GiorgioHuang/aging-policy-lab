"""Per-capita units: scoring and analytics must report counts the same way."""
from datetime import date

from hapi_pipeline.analytics import descriptive
from hapi_pipeline.indicators import percapita

POP = [(2019, 225_000.0), (2020, 230_000.0), (2021, 235_000.0)]
WF = "care_access.ltc_workforce_per_1k_65plus"


def test_same_year_denominator():
    v, d, dy = percapita.apply(14_000.0, {"scale": 1000}, POP, 2020)
    assert (round(v, 3), d, dy) == (60.870, 230_000.0, 2020)


def test_carry_forward_is_bounded():
    assert percapita.lookup_denominator(POP, 2023) == (235_000.0, 2021)
    assert percapita.lookup_denominator(POP, 2024) == (None, None)  # 3 years: too far


def test_never_carried_backward():
    # Dividing a 2005 headcount by the 2019 population was the bug.
    assert percapita.apply(10_000.0, {"scale": 1000}, POP, 2005) == (None, None, None)


class FakeCursor:
    """Answers descriptive._raw_series by indicator code."""

    def __init__(self, series):
        self.series, self._rows = series, []

    def execute(self, _sql, params):
        self._rows = self.series.get(params[0], [])

    def fetchall(self):
        return self._rows


def test_analytics_series_is_in_indicator_units():
    cur = FakeCursor({
        WF: [(date(2018, 1, 1), 13_000.0), (date(2019, 1, 1), 13_500.0),
             (date(2020, 1, 1), 13_800.0)],
        "demography.population_65plus": [(date(y, 1, 1), p) for y, p in POP],
    })
    series = descriptive.load_series(cur, WF, "CA-NS")
    # 2018 has no population of its own -> dropped; others are workers per 1,000.
    assert [(ps.year, round(v, 2)) for ps, v in series] == [(2019, 60.0), (2020, 60.0)]


def test_series_without_rule_is_unchanged():
    cur = FakeCursor({"health.life_expectancy_65": [(date(2020, 1, 1), 21.0)]})
    assert descriptive.load_series(cur, "health.life_expectancy_65", "CA") == [
        (date(2020, 1, 1), 21.0)]
