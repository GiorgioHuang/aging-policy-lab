"""Synthetic ITS appendix example: reproducible, independently checked, honest."""
import sys
from pathlib import Path

import pytest

from hapi_pipeline.analytics import its, synthetic

sys.path.insert(0, str(Path(__file__).parent))
from its_reference import segmented_ols_hac  # noqa: E402

TERMS = ("intercept", "pre_trend", "level_change", "slope_change")


def test_generator_reproduces_the_committed_csv_byte_for_byte():
    assert synthetic.CSV_PATH.read_text() == synthetic.to_csv(synthetic.generate())


def test_execution_recovers_the_known_parameters():
    ex = synthetic.demo()["execution"]
    assert ex["status"] == "ok" and (ex["n_pre"], ex["n_post"]) == (12, 8)
    for k in TERMS:
        assert ex[k]["ci_low"] <= synthetic.TRUE[k] <= ex[k]["ci_high"], k


def test_refusal_when_a_segment_is_too_short():
    rf = synthetic.demo()["refusal"]
    assert rf["status"] == "insufficient_data"
    assert (rf["n_pre"], rf["n_post"]) == (12, 2)
    assert "level_change" not in rf  # no coefficients reported


def test_independent_implementation_matches_coefficients_and_ses():
    y = [v for _, v in synthetic.generate()]
    beta, se, r2 = segmented_ols_hac(y, synthetic.N_PRE, maxlags=1)
    ex = synthetic.demo()["execution"]
    for i, k in enumerate(TERMS):
        assert ex[k]["coef"] == pytest.approx(beta[i], abs=1e-3)
        assert ex[k]["se"] == pytest.approx(se[i], abs=1e-3)
    assert ex["r_squared"] == pytest.approx(r2, abs=1e-3)


def test_appendix_text_carries_the_demonstration_statement():
    md = synthetic.render_markdown(synthetic.demo())
    assert its.DEMONSTRATION_ONLY in md
    assert "insufficient_data" in md
