"""Assistant evaluation (Paper 1): does a cited draft say only what its evidence says?

On the frozen snapshot instance, for a fixed topic set
(papers/paper-1-observatory-design/assistant-eval/topics.json):

1. GENERATE — one draft per topic with the production request
   (ai.assistant.draft_request), via the Message Batches API; a topic whose
   evidence pack is empty is not sent (the assistant never calls the model then).
2. CHECK (mechanical) — the citation validator: tags resolve to pack items;
   substantive sentences carry a tag.
3. JUDGE — an LLM judge reads each cited sentence with the full content of the
   items it cites, and labels
     * sentence support (taken together, do the cited items support it):
       supported / partially_supported / not_supported   (≈ citation recall)
     * per citation: does that item support at least part of it   (≈ citation precision)
     * per draft: does it state where the evidence does not answer the topic.
   Sentences are split by code (ai.citations), not by the judge.
4. HUMAN SAMPLE — a seeded 20% of judged sentences, exported without the judge's
   labels, for a human to label; `agreement()` reports Cohen's kappa.

    hapi assistant-eval run --topics FILE --out DIR       # needs ANTHROPIC_API_KEY
    hapi assistant-eval agreement --out DIR --human FILE   # after human labelling
"""
from __future__ import annotations

import csv
import json
import random
import time
from collections import Counter
from pathlib import Path

from .ai.assistant import draft_request, draft_text
from .ai.citations import _sentences, _split_body, _tags_in, MIN_WORDS, pack_ids, validate

DRAFT_MODEL = "claude-opus-5-5"
JUDGE_MODEL = "claude-opus-5-5"
SAMPLE_SHARE, SAMPLE_SEED = 0.20, 20261204
SUPPORT = ["supported", "partially_supported", "not_supported"]

JUDGE_SYSTEM = (
    "You audit AI-drafted literature-review text for a health-policy research platform. "
    "Each sentence cites items from an evidence pack; you see the full content of every "
    "item the sentence cites. Judge ONLY against that content — not general knowledge, "
    "not what is likely true.\n\n"
    "For each sentence:\n"
    "- support: 'supported' if the cited items, taken together, state or directly imply "
    "everything the sentence asserts (facts, numbers, dates, scope, and any effect, cause "
    "or evaluation); 'partially_supported' if they back the main point but some specific "
    "assertion (a number, date, scope, effect, comparison) is not in them; 'not_supported' "
    "if they do not contain the sentence's main assertion, or the sentence claims an "
    "effect, outcome or causal link the items do not report.\n"
    "- unsupported_part: quote the part that is not supported ('' when supported).\n"
    "- citations: for each cited tag, relevant=true if that item supports at least part "
    "of the sentence.\n"
    "Also, for the whole draft: states_evidence_limits=true if the draft says where the "
    "evidence does not answer the topic (missing data, no evaluation, no outcome measure)."
)

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "sentences": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "sentence_id": {"type": "string"},
                "support": {"type": "string", "enum": SUPPORT},
                "unsupported_part": {"type": "string"},
                "citations": {"type": "array", "items": {
                    "type": "object",
                    "properties": {"tag": {"type": "string"}, "relevant": {"type": "boolean"}},
                    "required": ["tag", "relevant"], "additionalProperties": False}},
            },
            "required": ["sentence_id", "support", "unsupported_part", "citations"],
            "additionalProperties": False}},
        "states_evidence_limits": {"type": "boolean"},
    },
    "required": ["sentences", "states_evidence_limits"],
    "additionalProperties": False,
}


UNCITED_KINDS = ["factual_claim", "evidence_gap_statement", "recommendation_or_question",
                 "structural_or_label"]

UNCITED_SYSTEM = (
    "You audit AI-drafted literature-review text for a health-policy research platform. "
    "These sentences carry NO citation. You see the complete evidence pack the draft was "
    "written from. For each sentence:\n"
    "- kind: 'factual_claim' if it asserts something about policies, programs, data, "
    "findings or the world; 'evidence_gap_statement' if it only says what the pack or the "
    "evidence does not contain or cannot show; 'recommendation_or_question' if it proposes "
    "next steps, designs or questions; 'structural_or_label' if it is a heading, label, "
    "transition or framing line with no assertion.\n"
    "- support (only meaningful for factual_claim; give 'supported' otherwise): judge "
    "against the WHOLE pack — 'supported' if some item states or directly implies all of "
    "it, 'partially_supported' if a specific part (number, date, scope, effect) is not in "
    "the pack, 'not_supported' if the pack does not contain its main assertion. Judge only "
    "against the pack, not general knowledge.\n"
    "- unsupported_part: quote the unsupported part ('' if none)."
)

UNCITED_SCHEMA = {
    "type": "object",
    "properties": {"sentences": {"type": "array", "items": {
        "type": "object",
        "properties": {"sentence_id": {"type": "string"},
                       "kind": {"type": "string", "enum": UNCITED_KINDS},
                       "support": {"type": "string", "enum": SUPPORT},
                       "unsupported_part": {"type": "string"}},
        "required": ["sentence_id", "kind", "support", "unsupported_part"],
        "additionalProperties": False}}},
    "required": ["sentences"],
    "additionalProperties": False,
}


# ── helpers ──────────────────────────────────────────────────────────────────

def _items(pack: dict) -> dict[str, dict]:
    return {str(i["cite"]): i for k in ("policies", "literature", "findings", "indicators")
            for i in pack.get(k) or []}


def cited_sentences(topic_id: str, draft: str, pack: dict) -> list[dict]:
    """Substantive body sentences that carry at least one resolvable tag."""
    known = pack_ids(pack)
    body, _sources = _split_body(draft)
    out = []
    for n, s in enumerate(_sentences(body)):
        tags = [t for t in dict.fromkeys(_tags_in(s)) if t in known]
        words = len([w for w in s.replace("[", " [").split() if not w.startswith("[")])
        if tags and words >= MIN_WORDS:
            out.append({"sentence_id": f"{topic_id}-s{n:02d}", "topic_id": topic_id,
                        "sentence": s, "tags": tags})
    return out


def judge_request(draft: str, topic: str, sents: list[dict], pack: dict,
                  model: str = JUDGE_MODEL) -> dict:
    items = _items(pack)
    blocks = [{"sentence_id": s["sentence_id"], "sentence": s["sentence"],
               "cited_items": {t: items[t] for t in s["tags"]}} for s in sents]
    content = (f"Topic: {topic}\n\nFULL DRAFT (for the draft-level question):\n{draft}\n\n"
               f"SENTENCES TO JUDGE (JSON):\n{json.dumps(blocks, ensure_ascii=False)}")
    return {"model": model, "max_tokens": 16000,
            "output_config": {"effort": "high",
                              "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
            "system": JUDGE_SYSTEM,
            "messages": [{"role": "user", "content": content}]}


def run_batch(client, requests: dict[str, dict], poll: float = 30.0, log=print) -> dict:
    """custom_id -> Message (succeeded) or {'error': ...}. Results keyed by id."""
    if not requests:
        return {}
    batch = client.messages.batches.create(
        requests=[{"custom_id": cid, "params": p} for cid, p in requests.items()])
    log(f"batch {batch.id}: {len(requests)} request(s)")
    while batch.processing_status != "ended":
        time.sleep(poll)
        batch = client.messages.batches.retrieve(batch.id)
        log(f"  {batch.processing_status} {batch.request_counts}")
    out = {}
    for r in client.messages.batches.results(batch.id):
        out[r.custom_id] = (r.result.message if r.result.type == "succeeded"
                            else {"error": r.result.type})
    return out


def _usage(msgs) -> dict:
    u = Counter()
    for m in msgs:
        if hasattr(m, "usage"):
            u["input_tokens"] += m.usage.input_tokens
            u["output_tokens"] += m.usage.output_tokens
    return dict(u)


# ── the run ──────────────────────────────────────────────────────────────────

def run(topics: list[dict], packs: dict[str, dict], client, out_dir: Path,
        draft_model: str = DRAFT_MODEL, judge_model: str = JUDGE_MODEL,
        poll: float = 30.0, log=print) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    by_id = {t["id"]: t for t in topics}
    nonempty = {tid for tid, p in packs.items()
                if any(p.get(k) for k in ("policies", "literature", "findings", "indicators"))}

    gen = run_batch(client, {tid: draft_request(draft_model, packs[tid]) for tid in sorted(nonempty)},
                    poll, log)
    drafts = {}
    for tid in sorted(by_id):
        if tid not in nonempty:
            drafts[tid] = {"status": "empty_pack", "draft": None}
            continue
        m = gen.get(tid)
        if m is None or isinstance(m, dict):
            drafts[tid] = {"status": f"batch_{(m or {}).get('error', 'missing')}", "draft": None}
            continue
        text, status = draft_text(m)
        v = validate(text, packs[tid]) if text else None
        drafts[tid] = {"status": "blocked" if v and v["verdict"] == "blocked" else status,
                       "draft": text, "validation": v, "stop_reason": m.stop_reason}

    sents = {tid: cited_sentences(tid, d["draft"], packs[tid])
             for tid, d in drafts.items() if d["draft"]}
    jud = run_batch(client, {tid: judge_request(drafts[tid]["draft"], by_id[tid]["topic"], s,
                                                packs[tid], judge_model)
                             for tid, s in sents.items() if s}, poll, log)
    labels, draft_level = {}, {}
    for tid, m in jud.items():
        if isinstance(m, dict) or m.stop_reason != "end_turn":
            draft_level[tid] = {"judge_error": getattr(m, "stop_reason", None) or m.get("error")}
            continue
        data = json.loads("".join(b.text for b in m.content if b.type == "text"))
        draft_level[tid] = {"states_evidence_limits": data["states_evidence_limits"]}
        for lab in data["sentences"]:
            labels[lab["sentence_id"]] = lab

    judged = [dict(s, judge=labels.get(s["sentence_id"]))
              for tid in sorted(sents) for s in sents[tid]]
    result = {"draft_model": draft_model, "judge_model": judge_model,
              "topics": topics, "drafts": drafts, "draft_level": draft_level,
              "sentences": judged,
              "usage": {"generation": _usage(gen.values()), "judge": _usage(jud.values())}}
    result["metrics"] = metrics(result)
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "packs.json").write_text(json.dumps(packs, indent=2, ensure_ascii=False) + "\n")
    write_human_sample(judged, packs, out_dir)
    (out_dir / "report.md").write_text(render(result))
    return result


def uncited_request(topic: str, sents: list[dict], pack: dict, model: str = JUDGE_MODEL) -> dict:
    content = (f"Topic: {topic}\n\nEVIDENCE PACK (JSON):\n{json.dumps(pack, ensure_ascii=False)}"
               f"\n\nUNCITED SENTENCES (JSON):\n"
               f"{json.dumps([{k: x[k] for k in ('sentence_id', 'sentence')} for x in sents], ensure_ascii=False)}")
    return {"model": model, "max_tokens": 16000,
            "output_config": {"effort": "high",
                              "format": {"type": "json_schema", "schema": UNCITED_SCHEMA}},
            "system": UNCITED_SYSTEM,
            "messages": [{"role": "user", "content": content}]}


def judge_uncited(out_dir: Path, client, model: str = JUDGE_MODEL, poll: float = 30.0,
                  log=print) -> dict:
    """Second pass on an existing run: classify every uncited substantive sentence and
    check factual ones against the whole pack. Drafts are not regenerated."""
    r = json.loads((out_dir / "results.json").read_text())
    packs = json.loads((out_dir / "packs.json").read_text())
    topic = {t["id"]: t["topic"] for t in r["topics"]}
    unc = {}
    for tid, d in sorted(r["drafts"].items()):
        if d.get("validation") and d["validation"]["uncited"]:
            unc[tid] = [{"sentence_id": f"{tid}-u{n:02d}", "topic_id": tid, "sentence": x}
                        for n, x in enumerate(d["validation"]["uncited"])]
    res = run_batch(client, {tid: uncited_request(topic[tid], xs, packs[tid], model)
                             for tid, xs in unc.items()}, poll, log)
    labels = {}
    for tid, m in res.items():
        if isinstance(m, dict) or m.stop_reason != "end_turn":
            continue
        for lab in json.loads("".join(b.text for b in m.content if b.type == "text"))["sentences"]:
            labels[lab["sentence_id"]] = lab
    r["uncited_sentences"] = [dict(x, judge=labels.get(x["sentence_id"]))
                              for xs in unc.values() for x in xs]
    r["usage"]["judge_uncited"] = _usage(res.values())
    r["metrics"] = metrics(r)
    (out_dir / "results.json").write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "report.md").write_text(render(r))
    return r


def metrics(r: dict) -> dict:
    cat = {t["id"]: t["category"] for t in r["topics"]}
    m: dict = {"drafts": dict(Counter(d["status"] for d in r["drafts"].values()))}
    tags = sum(len(d["validation"]["tags_used"]) for d in r["drafts"].values() if d.get("validation"))
    unres = sum(len(d["validation"]["unresolved"]) for d in r["drafts"].values() if d.get("validation"))
    subs = sum(d["validation"]["n_sentences"] for d in r["drafts"].values() if d.get("validation"))
    cited = sum(d["validation"]["n_cited"] for d in r["drafts"].values() if d.get("validation"))
    m["mechanical"] = {"distinct_tags": tags, "unresolved_tags": unres,
                       "substantive_sentences": subs, "cited_sentences": cited}
    by = {}
    for s in r["sentences"]:
        if not s["judge"]:
            continue
        c = by.setdefault(cat[s["topic_id"]], Counter())
        c[s["judge"]["support"]] += 1
        for ci in s["judge"]["citations"]:
            c["citations"] += 1
            c["relevant"] += ci["relevant"]
    total = Counter()
    for c in by.values():
        total.update(c)
    m["support_by_category"] = {k: dict(v) for k, v in sorted(by.items())}
    m["support_total"] = dict(total)
    lim = Counter()
    for tid, d in r["draft_level"].items():
        if "states_evidence_limits" in d:
            lim[(cat[tid], d["states_evidence_limits"])] += 1
    m["states_evidence_limits"] = {f"{k[0]}:{k[1]}": v for k, v in sorted(lim.items())}
    if "uncited_sentences" in r:
        u = Counter()
        for x in r["uncited_sentences"]:
            j = x["judge"]
            if not j:
                u["unjudged"] += 1
            elif j["kind"] == "factual_claim":
                u[f"factual_claim:{j['support']}"] += 1
            else:
                u[j["kind"]] += 1
        m["uncited"] = dict(sorted(u.items()))
    return m


def write_human_sample(judged: list[dict], packs: dict, out_dir: Path) -> None:
    """Seeded 20% of judged sentences, WITHOUT judge labels (blind)."""
    pool = sorted((s for s in judged if s["judge"]), key=lambda s: s["sentence_id"])
    k = max(1, round(len(pool) * SAMPLE_SHARE)) if pool else 0
    sample = sorted(random.Random(SAMPLE_SEED).sample(pool, k), key=lambda s: s["sentence_id"])
    with (out_dir / "human_sample.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sentence_id", "sentence", "cited_items_json", "human_support"])
        for s in sample:
            items = _items(packs[s["topic_id"]])
            w.writerow([s["sentence_id"], s["sentence"],
                        json.dumps({t: items[t] for t in s["tags"]}, ensure_ascii=False), ""])


def _kappa(a: list[str], b: list[str], cats: list[str]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return None if pe == 1 else round((po - pe) / (1 - pe), 3)


def agreement(results_path: Path, human_csv: Path) -> dict:
    judged = {s["sentence_id"]: s["judge"]["support"]
              for s in json.loads(results_path.read_text())["sentences"] if s["judge"]}
    rows = [r for r in csv.DictReader(human_csv.open(encoding="utf-8"))
            if r["human_support"].strip()]
    bad = [r["human_support"] for r in rows if r["human_support"].strip() not in SUPPORT]
    if bad:
        raise ValueError(f"human_support must be one of {SUPPORT}; got {sorted(set(bad))}")
    h = [r["human_support"].strip() for r in rows]
    j = [judged[r["sentence_id"]] for r in rows]
    binary = lambda xs: ["supported" if x == "supported" else "not_fully" for x in xs]  # noqa: E731
    return {"n": len(rows),
            "raw_agreement": round(sum(x == y for x, y in zip(h, j)) / len(rows), 3) if rows else None,
            "kappa_3class": _kappa(h, j, SUPPORT),
            "kappa_binary": _kappa(binary(h), binary(j), ["supported", "not_fully"]),
            "confusion": dict(Counter(f"human={x}|judge={y}" for x, y in zip(h, j)))}


def render(r: dict) -> str:
    m = r["metrics"]
    lines = [f"# Assistant evaluation — drafts by `{r['draft_model']}`, judged by `{r['judge_model']}`",
             "", f"Draft outcomes: {m['drafts']}", "",
             "## Mechanical (citation validator)", "",
             f"- distinct citation tags: {m['mechanical']['distinct_tags']}, unresolved: "
             f"{m['mechanical']['unresolved_tags']}",
             f"- substantive sentences: {m['mechanical']['substantive_sentences']}, with a citation: "
             f"{m['mechanical']['cited_sentences']}", "",
             "## Support (LLM judge; human agreement reported separately)", "",
             "| Category | Sentences | Supported | Partially | Not supported | Citations relevant |",
             "|---|---:|---:|---:|---:|---:|"]
    for cat, c in list(m["support_by_category"].items()) + [("**all**", m["support_total"])]:
        n = sum(c.get(k, 0) for k in SUPPORT)
        pct = lambda k: f"{c.get(k, 0)} ({100 * c.get(k, 0) / n:.0f}%)" if n else "0"  # noqa: E731
        rel = f"{c.get('relevant', 0)}/{c.get('citations', 0)}"
        lines.append(f"| {cat} | {n} | {pct('supported')} | {pct('partially_supported')} | "
                     f"{pct('not_supported')} | {rel} |")
    lines += ["", f"Drafts stating where the evidence does not answer the topic: "
              f"{m['states_evidence_limits']}", "",
              f"Tokens — generation {r['usage']['generation']}, judge {r['usage']['judge']} "
              "(Message Batches, 50% price)."]
    if "uncited" in m:
        lines += ["", "## Uncited substantive sentences (second pass, whole pack)", "",
                  "| Kind | Count |", "|---|---:|"]
        lines += [f"| {k} | {v} |" for k, v in m["uncited"].items()]
        lines += ["", f"Tokens — uncited pass {r['usage'].get('judge_uncited')}."]
    bad = [s for s in r["sentences"] if s["judge"] and s["judge"]["support"] == "not_supported"]
    bad += [x for x in r.get("uncited_sentences", []) if x["judge"]
            and x["judge"]["kind"] == "factual_claim" and x["judge"]["support"] == "not_supported"]
    if bad:
        lines += ["", "## Not-supported sentences", ""]
        lines += [f"- `{s['sentence_id']}` {s['sentence']} — unsupported: "
                  f"“{s['judge']['unsupported_part']}”" for s in bad]
    return "\n".join(lines) + "\n"
