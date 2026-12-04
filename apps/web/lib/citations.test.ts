// Runs the cases shared with the pipeline validator:
//   node --experimental-strip-types apps/web/lib/citations.test.ts
import { readFileSync } from "node:fs";
import { validateCitations } from "./citations.ts";

const path = new URL("../../../pipeline/tests/fixtures/citation_cases.json", import.meta.url);
const { pack, cases } = JSON.parse(readFileSync(path, "utf8"));
let failed = 0;
for (const c of cases) {
  const r = validateCitations(c.draft, pack);
  const ok =
    r.verdict === c.verdict &&
    JSON.stringify(r.unresolved) === JSON.stringify(c.unresolved) &&
    r.uncited.length === c.n_uncited;
  if (!ok) {
    failed++;
    console.error(`✗ ${c.name}: got ${JSON.stringify(r)}`);
  }
}
console.log(`${cases.length - failed}/${cases.length} citation cases passed`);
process.exit(failed ? 1 : 0);
