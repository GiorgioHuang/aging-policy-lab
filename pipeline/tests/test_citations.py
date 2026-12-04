"""Citation validator: resolution + coverage, on cases shared with the web app."""
import json
from pathlib import Path

import pytest

from hapi_pipeline.ai.citations import pack_ids, validate

CASES = json.loads((Path(__file__).parent / "fixtures" / "citation_cases.json").read_text())


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda c: c["name"])
def test_shared_case(case):
    report = validate(case["draft"], CASES["pack"])
    assert report["verdict"] == case["verdict"]
    assert report["unresolved"] == case["unresolved"]
    assert len(report["uncited"]) == case["n_uncited"]


def test_pack_ids():
    assert pack_ids(CASES["pack"]) == {"P1", "P2", "L1", "F1", "I:care_access.ltc_waitlist_ns"}


def test_report_counts():
    r = validate(CASES["cases"][4]["draft"], CASES["pack"])
    assert (r["n_sentences"], r["n_cited"]) == (2, 1)
