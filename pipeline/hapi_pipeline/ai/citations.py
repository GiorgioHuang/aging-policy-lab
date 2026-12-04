"""Citation validation for assistant drafts (docs/08 §4).

What this checks, mechanically:
  * RESOLUTION — every citation tag ([P3], [L2], [F1], [I:code]) names an item
    that is in the evidence pack the draft was generated from;
  * COVERAGE — every substantive sentence of the body carries at least one tag.

What it does NOT check: whether the cited item supports the sentence. A draft can
cite a real pack item for a claim that item does not make (P1 announces a program;
the draft says P1 reduced falls). Support is measured separately (the assistant
evaluation), never inferred from a valid tag.

Policy (verdict):
  * any unresolved tag            -> 'blocked'  (the draft is withheld);
  * uncited substantive sentences -> 'flagged'  (shown, with those sentences listed);
  * otherwise                     -> 'pass'.

The web app implements the same rules in apps/web/lib/citations.ts; both run the
shared cases in pipeline/tests/fixtures/citation_cases.json.
"""
from __future__ import annotations

import re

# A bracket group, e.g. "[P3]", "[P3, L2]", "[I:care_access.ltc_waitlist_ns]".
_BRACKET = re.compile(r"\[([^\[\]\n]{1,120})\]")
# A token that is meant as a citation id (well-formed or not).
_ID = re.compile(r"^(?:[PLF]\d+|I:[A-Za-z0-9_.]+)$")
_LOOKS_LIKE_ID = re.compile(r"^(?:[PLF]\s*-?\s*\d+|I\s*:\s*\S+)$")
_SOURCES_HEADING = re.compile(r"^\s*(?:#+\s*)?\**\s*(sources|references)\s*:?\s*\**\s*$", re.I)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
MIN_WORDS = 6  # shorter fragments (headings, labels) are not claims


def pack_ids(pack: dict) -> set[str]:
    """Every citable id in an evidence pack."""
    ids: set[str] = set()
    for key in ("policies", "literature", "findings", "indicators"):
        for item in pack.get(key) or []:
            if item.get("cite"):
                ids.add(str(item["cite"]))
    return ids


def _tokens(group: str) -> list[str]:
    return [t.strip() for t in re.split(r"[,;]", group) if t.strip()]


def _tags_in(text: str) -> list[str]:
    """Citation-like tokens in text, in order (malformed ones included)."""
    out: list[str] = []
    for m in _BRACKET.finditer(text):
        toks = _tokens(m.group(1))
        if toks and all(_LOOKS_LIKE_ID.match(t) for t in toks):
            out.extend(toks)
    return out


def _split_body(draft: str) -> tuple[str, str]:
    """(body, sources section) — the Sources list maps tags to titles."""
    lines = draft.splitlines()
    for i, line in enumerate(lines):
        if _SOURCES_HEADING.match(line):
            return "\n".join(lines[:i]), "\n".join(lines[i + 1:])
    return draft, ""


def _sentences(body: str) -> list[str]:
    """Sentences of the body's prose paragraphs; a tag that follows the full stop
    ("... rose. [P1]") is attached to the sentence before it."""
    out: list[str] = []
    for para in re.split(r"\n\s*\n", body):
        para = " ".join(line.strip() for line in para.splitlines()
                        if line.strip() and not line.strip().startswith("#"))
        if not para:
            continue
        for part in _SENTENCE_END.split(para):
            lead = re.match(r"^((?:\[[^\[\]\n]{1,120}\]\s*)+)(.*)$", part)
            if lead and out and _tags_in(lead.group(1)):
                out[-1] = f"{out[-1]} {lead.group(1).strip()}"
                part = lead.group(2)
            if part.strip():
                out.append(part.strip())
    return out


def validate(draft: str, pack: dict) -> dict:
    """Check a draft against its pack. Returns a JSON-able report with a verdict."""
    known = pack_ids(pack)
    body, sources = _split_body(draft)
    used = _tags_in(body) + _tags_in(sources)
    unresolved = sorted({t for t in used if not (_ID.match(t) and t in known)})
    sentences = _sentences(body)
    substantive = [s for s in sentences
                   if len(re.sub(r"\[[^\]]*\]", "", s).split()) >= MIN_WORDS]
    uncited = [s for s in substantive if not _tags_in(s)]
    verdict = "blocked" if unresolved else ("flagged" if uncited else "pass")
    return {
        "verdict": verdict,
        "tags_used": sorted(set(used)),
        "unresolved": unresolved,
        "n_sentences": len(substantive),
        "n_cited": len(substantive) - len(uncited),
        "uncited": uncited,
    }
