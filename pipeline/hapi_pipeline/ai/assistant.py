"""AI Research Assistant (docs/08): topic → grounded evidence pack → cited draft.

Retrieval is plain SQL over the platform's own stores (Policy Library, indicators,
findings) plus the literature KB — the same data the dashboards use. The Claude
draft must cite an item id from the pack for every claim and may not invent
sources; analytic results keep their evidence label (Descriptive / Demonstration
only) and are never presented as policy effects (docs/08 §4).
"""
from __future__ import annotations

import json
import os
import re

from .citations import validate

DEFAULT_MODEL = os.getenv("HAPI_SUMMARY_MODEL", "claude-opus-4-8")

DRAFT_SYSTEM = (
    "You draft cited literature-review starting points for a Canadian healthy-aging "
    "policy research platform. STRICT RULES: (1) Every factual claim must end with a "
    "citation tag in square brackets referencing an item id from the EVIDENCE PACK "
    "(e.g. [P3], [L2], [F1], [I:care_access.regular_provider_65plus]). (2) Use ONLY "
    "the pack — never invent sources, numbers, or references. (3) When you mention an "
    "analytic finding, state its evidence label exactly as given (Descriptive, or "
    "Demonstration only) and NEVER present any finding as evidence that a policy caused "
    "an outcome. (4) This is a draft + evidence for "
    "a human researcher, not a verdict. Structure: Background, Policy landscape, "
    "Evidence & indicators, Gaps & next steps. 250-450 words. End with a 'Sources' list "
    "mapping each tag you used to its title."
)


def evidence_label(strength: str) -> str:
    """Human label for analysis_finding.evidence_strength (migration 0011)."""
    return {"descriptive": "Descriptive",
            "demonstration_only": "Demonstration only"}.get(strength, strength)


_STOPWORDS = {
    "and", "the", "for", "with", "from", "that", "this", "policy", "policies",
    "are", "was", "were", "have", "has", "about", "into", "over", "near",
}


def _terms(topic: str) -> list[str]:
    words = (w.lower() for w in re.findall(r"[a-zA-Z][a-zA-Z\-]{2,}", topic))
    return [w for w in words if w not in _STOPWORDS]


def _matches(text: str | None, terms: list[str]) -> bool:
    if not text:
        return False
    t = text.lower()
    return any(term in t for term in terms)


def build_evidence_pack(conn, topic: str) -> dict:
    terms = _terms(topic) or [""]
    with conn.cursor() as cur:
        # policies
        cur.execute(
            """SELECT p.id, j.code, p.title, p.department, p.released_at::text,
                      p.lifecycle_status, p.theme, p.ai_summary, p.full_text
                 FROM policy p JOIN jurisdiction j ON j.id = p.jurisdiction_id"""
        )
        policies = []
        for pid, jur, title, dept, rel, life, theme, summ, full in cur.fetchall():
            hay = " ".join([title or "", " ".join(theme or []), summ or "", full or ""])
            if _matches(hay, terms):
                policies.append({
                    "cite": f"P{pid}", "title": title, "jurisdiction": jur,
                    "department": dept, "released_at": rel, "lifecycle": life,
                    "theme": theme or [],
                    # The curated description the item was matched on: without it
                    # the model sees a title and is asked to cite it for content.
                    "text": full,
                    "summary": summ,  # AI summary (production only; may be null)
                })

        # literature
        cur.execute("SELECT id, title, authors, year, venue, url, abstract, topics FROM literature")
        literature = []
        for lid, title, authors, year, venue, url, abstract, topics in cur.fetchall():
            hay = " ".join([title or "", abstract or "", " ".join(topics or [])])
            if _matches(hay, terms):
                literature.append({
                    "cite": f"L{lid}", "title": title, "authors": authors, "year": year,
                    "venue": venue, "url": url, "abstract": abstract,
                })

        # findings
        cur.execute(
            """SELECT id, title, evidence_strength, method, indicator_code,
                      jurisdiction_code, result, assumptions, limitations
                 FROM analysis_finding"""
        )
        findings = []
        for fid, title, strength, method, ind, jur, result, assum, limits in cur.fetchall():
            hay = " ".join([title or "", ind or "", jur or ""])
            if _matches(hay, terms) or _matches(topic, [(ind or "").split(".")[0]]):
                findings.append({
                    "cite": f"F{fid}", "title": title,
                    "evidence_label": evidence_label(strength), "method": method,
                    "indicator": ind, "jurisdiction": jur,
                    "result": result, "assumptions": assum, "limitations": limits,
                })

        # indicators referenced by the matched policies/findings + latest HAPI score
        codes = sorted({f["indicator"] for f in findings if f["indicator"]})
        indicators = []
        for code in codes:
            cur.execute(
                """SELECT i.name, j.code, h.period::text, h.score::text
                     FROM hapi_score h JOIN jurisdiction j ON j.id=h.jurisdiction_id
                     JOIN indicator i ON i.code=%s
                    WHERE h.domain='care_access'
                 ORDER BY j.code, h.period DESC""",
                (code,),
            )
            rows = cur.fetchall()
            name = rows[0][0] if rows else code
            latest = {}
            for _, jur, period, score in rows:
                latest.setdefault(jur, {"jurisdiction": jur, "period": period, "care_access_score": score})
            indicators.append({"cite": f"I:{code}", "code": code, "name": name,
                               "latest_hapi_care_access": list(latest.values())})

    return {"topic": topic, "policies": policies, "literature": literature,
            "findings": findings, "indicators": indicators}


DRAFT_EFFORT = "medium"
DRAFT_MAX_TOKENS = 16000  # adaptive thinking shares this budget on current models


def draft_request(model: str, pack: dict) -> dict:
    """The exact Messages API request for a draft (used live and by the evaluation's
    batch run, so the evaluation measures the production request)."""
    return {
        "model": model,
        "max_tokens": DRAFT_MAX_TOKENS,
        "output_config": {"effort": DRAFT_EFFORT},
        "system": DRAFT_SYSTEM,
        "messages": [{
            "role": "user",
            "content": f"Topic: {pack['topic']}\n\nEVIDENCE PACK (JSON):\n"
                       f"{json.dumps(pack, ensure_ascii=False)}",
        }],
    }


def draft_text(resp) -> tuple[str | None, str]:
    """(draft or None, status) from a Messages API response."""
    if resp.stop_reason == "refusal":
        return None, "refusal"
    if resp.stop_reason == "max_tokens":
        return None, "truncated"
    return "".join(b.text for b in resp.content if b.type == "text").strip() or None, "ok"


def draft_review(client, model: str, pack: dict) -> tuple[str | None, str]:
    return draft_text(client.messages.create(**draft_request(model, pack)))


def _pack_is_empty(pack: dict) -> bool:
    return not any(pack.get(k) for k in ("policies", "literature", "findings", "indicators"))


def research(conn, topic: str, model: str | None = None, client=None) -> dict:
    """Return {pack, draft, validation, status}.

    status: 'ok' | 'flagged' (uncited sentences) | 'blocked' (a tag outside the
    pack; draft withheld) | 'empty_pack' (nothing to cite; the model is not
    called) | 'refusal' | 'no_model' (no API key / SDK and no client given).
    `client` lets tests stand in for the Anthropic client."""
    pack = build_evidence_pack(conn, topic)
    out = {"pack": pack, "draft": None, "validation": None}
    if _pack_is_empty(pack):
        return {**out, "status": "empty_pack"}
    if client is None and os.getenv("ANTHROPIC_API_KEY"):
        try:
            from anthropic import Anthropic
            client = Anthropic()
        except ImportError:
            client = None
    if client is None:
        return {**out, "status": "no_model"}
    draft, status = draft_review(client, model or DEFAULT_MODEL, pack)
    if draft is None:
        return {**out, "status": status}  # refusal | truncated
    validation = validate(draft, pack)
    if validation["verdict"] == "blocked":
        return {**out, "validation": validation, "status": "blocked"}  # withheld
    return {**out, "draft": draft, "validation": validation,
            "status": "flagged" if validation["verdict"] == "flagged" else "ok"}
