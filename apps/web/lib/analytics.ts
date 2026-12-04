import { pool } from "./db";
import type { ChartPoint } from "@/components/TrendChart";

export type Finding = {
  id: string;
  title: string;
  evidenceStrength: "descriptive" | "demonstration_only";
  method: string;
  policyTitle: string | null;
  indicatorCode: string | null;
  jurisdictionCode: string | null;
  windowSpec: Record<string, unknown> | null;
  result: Record<string, unknown> | null;
  assumptions: string | null;
  limitations: string | null;
};

export async function getFindings(): Promise<Finding[]> {
  const { rows } = await pool.query<{
    id: string;
    title: string;
    evidence_strength: "descriptive" | "demonstration_only";
    method: string;
    policy_title: string | null;
    indicator_code: string | null;
    jurisdiction_code: string | null;
    window_spec: Record<string, unknown> | null;
    result: Record<string, unknown> | null;
    assumptions: string | null;
    limitations: string | null;
  }>(
    `SELECT f.id, f.title, f.evidence_strength, f.method, p.title AS policy_title,
            f.indicator_code, f.jurisdiction_code, f.window_spec, f.result,
            f.assumptions, f.limitations
       FROM analysis_finding f
  LEFT JOIN policy p ON p.id = f.policy_id
   ORDER BY f.method DESC, f.indicator_code, f.jurisdiction_code`,
  );
  return rows.map((r) => ({
    id: r.id,
    title: r.title,
    evidenceStrength: r.evidence_strength,
    method: r.method,
    policyTitle: r.policy_title,
    indicatorCode: r.indicator_code,
    jurisdictionCode: r.jurisdiction_code,
    windowSpec: r.window_spec,
    result: r.result,
    assumptions: r.assumptions,
    limitations: r.limitations,
  }));
}

/** The exact series a finding was computed on, in its reported units (the
 * pipeline stores it in result.series — per-capita indicators are converted
 * there, so a chart never shows raw counts under a per-capita name). */
export function findingSeries(f: Finding): ChartPoint[] {
  const raw = (f.result?.series ?? []) as Array<[string, number]>;
  return raw.map(([ps, value]) => ({
    // annual series -> "YYYY"; monthly -> "YYYY-MM"
    label: ps.endsWith("-01-01") ? ps.slice(0, 4) : ps.slice(0, 7),
    value: Number(value),
  }));
}
