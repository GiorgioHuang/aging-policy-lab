/**
 * Citation validation for assistant drafts — the same rules as
 * pipeline/hapi_pipeline/ai/citations.py, run on the same shared cases
 * (pipeline/tests/fixtures/citation_cases.json; see citations.test.ts).
 *
 * Checked mechanically:
 *   RESOLUTION — every tag ([P3], [L2], [F1], [I:code]) names an item in the pack;
 *   COVERAGE   — every substantive sentence of the body carries a tag.
 * NOT checked: whether the cited item supports the sentence. A valid tag shows
 * the item exists, not that it says what the sentence claims.
 *
 * Verdict: any unresolved tag → "blocked" (withhold the draft); uncited
 * substantive sentences → "flagged"; otherwise "pass".
 */

export type CitationReport = {
  verdict: "pass" | "flagged" | "blocked";
  tags_used: string[];
  unresolved: string[];
  n_sentences: number;
  n_cited: number;
  uncited: string[];
};

type PackLike = Record<string, unknown> & {
  policies?: { cite: string }[];
  literature?: { cite: string }[];
  findings?: { cite: string }[];
  indicators?: { cite: string }[];
};

const BRACKET = /\[([^[\]\n]{1,120})\]/g;
const ID = /^(?:[PLF]\d+|I:[A-Za-z0-9_.]+)$/;
const LOOKS_LIKE_ID = /^(?:[PLF]\s*-?\s*\d+|I\s*:\s*\S+)$/;
const SOURCES_HEADING = /^\s*(?:#+\s*)?\**\s*(sources|references)\s*:?\s*\**\s*$/i;
const LEADING_TAGS = /^((?:\[[^[\]\n]{1,120}\]\s*)+)([\s\S]*)$/;
const MIN_WORDS = 6; // shorter fragments (headings, labels) are not claims

export function packIds(pack: PackLike): Set<string> {
  const ids = new Set<string>();
  for (const key of ["policies", "literature", "findings", "indicators"] as const) {
    for (const item of pack[key] ?? []) if (item.cite) ids.add(String(item.cite));
  }
  return ids;
}

function tokens(group: string): string[] {
  return group.split(/[,;]/).map((t) => t.trim()).filter(Boolean);
}

function tagsIn(text: string): string[] {
  const out: string[] = [];
  for (const m of text.matchAll(BRACKET)) {
    const toks = tokens(m[1]);
    if (toks.length > 0 && toks.every((t) => LOOKS_LIKE_ID.test(t))) out.push(...toks);
  }
  return out;
}

function splitBody(draft: string): [string, string] {
  const lines = draft.split(/\r?\n/);
  const i = lines.findIndex((l) => SOURCES_HEADING.test(l));
  return i < 0 ? [draft, ""] : [lines.slice(0, i).join("\n"), lines.slice(i + 1).join("\n")];
}

function sentences(body: string): string[] {
  const out: string[] = [];
  for (const rawPara of body.split(/\n\s*\n/)) {
    const para = rawPara
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l && !l.startsWith("#"))
      .join(" ");
    if (!para) continue;
    for (let part of para.split(/(?<=[.!?])\s+/)) {
      const lead = LEADING_TAGS.exec(part);
      if (lead && out.length > 0 && tagsIn(lead[1]).length > 0) {
        out[out.length - 1] = `${out[out.length - 1]} ${lead[1].trim()}`;
        part = lead[2];
      }
      if (part.trim()) out.push(part.trim());
    }
  }
  return out;
}

const words = (s: string) => s.replace(/\[[^\]]*\]/g, "").split(/\s+/).filter(Boolean).length;

export function validateCitations(draft: string, pack: PackLike): CitationReport {
  const known = packIds(pack);
  const [body, sources] = splitBody(draft);
  const used = [...tagsIn(body), ...tagsIn(sources)];
  const unresolved = [...new Set(used.filter((t) => !(ID.test(t) && known.has(t))))].sort();
  const substantive = sentences(body).filter((s) => words(s) >= MIN_WORDS);
  const uncited = substantive.filter((s) => tagsIn(s).length === 0);
  return {
    verdict: unresolved.length > 0 ? "blocked" : uncited.length > 0 ? "flagged" : "pass",
    tags_used: [...new Set(used)].sort(),
    unresolved,
    n_sentences: substantive.length,
    n_cited: substantive.length - uncited.length,
    uncited,
  };
}
