"""Mutation check for the failure-behaviour tests (run by fault-tests.yml).

A scenario that cannot fail proves nothing. Each mutation breaks one specified
behaviour in memory; the scenario guarding it must then fail. Needs a fresh,
migrated, seeded DATABASE_URL per mutation:

    python tests/fault_mutations.py <mutation>      # exit 0 = scenario caught it
"""
import sys

from hapi_pipeline import faults
from hapi_pipeline.db import connect


def _validator():
    from hapi_pipeline.ai import assistant, citations
    orig = citations.validate
    assistant.validate = lambda d, p: {**orig(d, p), "verdict": "pass", "unresolved": []}
    return "F10"


def _percapita():
    from hapi_pipeline.indicators import percapita

    def backward(series, year):  # the pre-fix lookup: falls back to the earliest year
        if not series:
            return None, None
        best = next((yv for yv in reversed(series) if yv[0] <= year), None) or series[0]
        return best[1], best[0]
    percapita.lookup_denominator = backward
    return "F07"


def _parser():
    from hapi_pipeline import loader
    orig = loader._find_or_create_dataset_version
    loader._find_or_create_dataset_version = (
        lambda cur, ds, p, n, pv="1": orig(cur, ds, p, n, "1"))
    return "F03"


def _dedup():
    from hapi_pipeline import loader
    orig = loader._find_or_create_dataset_version
    n = {"i": 0}

    def always_new(cur, ds, p, rows, pv="1"):  # as if versions were not content-addressed
        n["i"] += 1
        return orig(cur, ds, p, rows, f"mut{n['i']}")
    loader._find_or_create_dataset_version = always_new
    return "F01"


MUTATIONS = {"validator": _validator, "percapita": _percapita, "parser": _parser,
             "dedup": _dedup}

if __name__ == "__main__":
    target = MUTATIONS[sys.argv[1]]()
    with connect() as conn:
        res = {r.id: r.passed for r in faults.run_all(conn)}
    caught = not res[target]
    print(f"mutation {sys.argv[1]}: {target} {'FAILED as it should' if caught else 'still PASSED'}")
    sys.exit(0 if caught else 1)
