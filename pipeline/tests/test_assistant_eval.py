"""Assistant evaluation plumbing, offline (stand-in batch client; no API calls)."""
import csv
import json
import re
from types import SimpleNamespace

from hapi_pipeline import assistant_eval as ev
from hapi_pipeline.ai.assistant import DRAFT_SYSTEM

PACK = {"topic": "home care", "policies": [
    {"cite": "P6", "title": "Home Care Expansion", "text": "Expands home care hours."},
    {"cite": "P21", "title": "Home Care (Continuing Care)", "text": "Publicly funded home care."}],
    "literature": [], "findings": [], "indicators": []}
EMPTY = {"topic": "cryptocurrency regulation", "policies": [], "literature": [],
         "findings": [], "indicators": []}
TOPICS = [{"id": "c02", "category": "core", "topic": "home care"},
          {"id": "e02", "category": "offtopic", "topic": "cryptocurrency regulation"}]
DRAFT = ("Nova Scotia expanded publicly funded home care hours for older adults [P6]. "
         "The expansion cut hospital admissions among seniors by a third [P6, P21]. "
         "Home care remains a core part of continuing care in the province [P21].")


class FakeBatches:
    def __init__(self):
        self.store, self.n = {}, 0

    def create(self, requests):
        self.n += 1
        bid = f"b{self.n}"
        self.store[bid] = requests
        return SimpleNamespace(id=bid, processing_status="ended", request_counts={})

    def retrieve(self, bid):
        return SimpleNamespace(id=bid, processing_status="ended", request_counts={})

    def results(self, bid):
        for r in self.store[bid]:
            p = r["params"]
            if p["system"] == DRAFT_SYSTEM:
                text = DRAFT
            elif p["system"] == ev.UNCITED_SYSTEM:
                ids = re.findall(r'"sentence_id": "([^"]+)"', p["messages"][0]["content"])
                text = json.dumps({"sentences": [
                    {"sentence_id": i, "kind": "factual_claim", "support": "not_supported",
                     "unsupported_part": "x"} for i in ids]})
            else:  # judge: label every sentence id it was given
                ids = re.findall(r'"sentence_id": "([^"]+)"', p["messages"][0]["content"])
                text = json.dumps({"states_evidence_limits": False, "sentences": [
                    {"sentence_id": i, "support": "not_supported" if "s01" in i else "supported",
                     "unsupported_part": "cut hospital admissions" if "s01" in i else "",
                     "citations": [{"tag": "P6", "relevant": "s01" not in i}]} for i in ids]})
            msg = SimpleNamespace(stop_reason="end_turn",
                                  content=[SimpleNamespace(type="text", text=text)],
                                  usage=SimpleNamespace(input_tokens=100, output_tokens=50))
            yield SimpleNamespace(custom_id=r["custom_id"],
                                  result=SimpleNamespace(type="succeeded", message=msg))


def _client():
    return SimpleNamespace(messages=SimpleNamespace(batches=FakeBatches()))


def test_end_to_end_offline(tmp_path):
    client = _client()
    r = ev.run(TOPICS, {"c02": PACK, "e02": EMPTY}, client, tmp_path, poll=0, log=lambda *_: None)
    assert r["drafts"]["e02"]["status"] == "empty_pack"          # model not called
    assert r["drafts"]["c02"]["status"] == "ok"
    gen_requests = client.messages.batches.store["b1"]
    assert [q["custom_id"] for q in gen_requests] == ["c02"]
    assert [s["sentence_id"] for s in r["sentences"]] == ["c02-s00", "c02-s01", "c02-s02"]
    assert r["metrics"]["support_total"]["not_supported"] == 1
    report = (tmp_path / "report.md").read_text()
    assert "## Not-supported sentences" in report and "`c02-s01`" in report
    rows = list(csv.DictReader((tmp_path / "human_sample.csv").open()))
    assert len(rows) == 1 and rows[0]["human_support"] == ""      # blind: no judge label


def test_agreement_and_kappa(tmp_path):
    ev.run(TOPICS, {"c02": PACK, "e02": EMPTY}, _client(), tmp_path, poll=0, log=lambda *_: None)
    res = json.loads((tmp_path / "results.json").read_text())
    human = tmp_path / "human.csv"
    with human.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sentence_id", "sentence", "cited_items_json", "human_support"])
        for s in res["sentences"]:
            w.writerow([s["sentence_id"], "", "", s["judge"]["support"]])
    a = ev.agreement(tmp_path / "results.json", human)
    assert a["n"] == 3 and a["raw_agreement"] == 1.0 and a["kappa_3class"] == 1.0


def test_kappa_known_value():
    # 8 of 10 agree (po = 0.8); both raters say y half the time (pe = 0.5) -> 0.6
    a = ["y"] * 5 + ["n"] * 5
    b = ["y", "y", "y", "y", "n", "n", "n", "n", "y", "n"]
    assert ev._kappa(a, b, ["y", "n"]) == 0.6


def test_judge_uncited_second_pass(tmp_path):
    draft_with_gap = DRAFT + " Waitlists for long-term care doubled in every region after 2020."
    client = _client()
    ev.run(TOPICS, {"c02": PACK, "e02": EMPTY}, client, tmp_path, poll=0, log=lambda *_: None)
    r = json.loads((tmp_path / "results.json").read_text())
    r["drafts"]["c02"]["validation"]["uncited"] = [draft_with_gap.split(". ")[-1]]
    (tmp_path / "results.json").write_text(json.dumps(r))
    out = ev.judge_uncited(tmp_path, client, poll=0, log=lambda *_: None)
    assert out["metrics"]["uncited"] == {"factual_claim:not_supported": 1}
    assert "Uncited substantive sentences" in (tmp_path / "report.md").read_text()

