import type { Metadata } from "next";
import Link from "next/link";
import { findingSeries, getFindings, type Finding } from "@/lib/analytics";
import { TrendChart, type ChartPoint, type ChartEvent } from "@/components/TrendChart";
import { ItsChart, type ItsModel } from "@/components/ItsChart";
import { pageMetadata } from "@/lib/seo";

export const metadata: Metadata = pageMetadata({
  title: "Policy Analytics",
  description:
    "Descriptive trends that place aging policies next to outcomes, and interrupted-time-series runs " +
    "shown as software demonstrations — no result here is presented as a policy effect.",
  path: "/analytics",
});

export const dynamic = "force-dynamic";

type Term = { coef: number; se: number; ci_low: number; ci_high: number; p: number };

const DEMONSTRATION_ONLY =
  "This example demonstrates software behavior; it does not estimate a policy effect. " +
  "Passing the minimum-points check establishes computational eligibility, not adequate " +
  "causal identification.";

/** Evidence strength and method are separate facts (migration 0011). */
function EvidenceBadge({ strength, method }: { strength: Finding["evidenceStrength"]; method: string }) {
  const label = strength === "demonstration_only" ? "Demonstration only" : "Descriptive";
  return (
    <>
      <span className={`tier tier-${strength}`}>{label}</span>
      <span className="tier tier-method">{method.toUpperCase()}</span>
    </>
  );
}

function num(v: unknown): string {
  const n = Number(v);
  return Number.isFinite(n) ? n.toLocaleString(undefined, { maximumFractionDigits: 1 }) : "—";
}

function TrendResult({ r }: { r: Record<string, unknown> }) {
  const pct = r.pct_change == null ? "—" : `${num(r.pct_change)}%`;
  return (
    <p className="meta">
      {r.from as string} → {r.to as string}: {num(r.start_value)} → {num(r.end_value)} (
      {pct}, {String(r.direction)})
    </p>
  );
}

function CoefRow({ label, t }: { label: string; t: Term | undefined }) {
  if (!t) return null;
  const sig = t.p < 0.05;
  return (
    <tr>
      <td>
        {label} {sig ? <span title="significant at p < 0.05" style={{ color: "#3ecf8e" }}>✱</span> : null}
      </td>
      <td style={{ textAlign: "right" }}>{num(t.coef)}</td>
      <td>[{num(t.ci_low)}, {num(t.ci_high)}]</td>
      <td>{t.p}</td>
    </tr>
  );
}

function ItsResult({ r }: { r: Record<string, unknown> }) {
  if (r.status !== "ok") {
    return <p className="meta">{String(r.note ?? "insufficient data")}</p>;
  }
  const rsq = r.r_squared == null ? null : num(r.r_squared);
  return (
    <>
      <table className="data" style={{ maxWidth: 540 }}>
        <thead>
          <tr><th>Effect</th><th style={{ textAlign: "right" }}>Coef</th><th>95% CI</th><th>p</th></tr>
        </thead>
        <tbody>
          <CoefRow label="Pre-trend (per step)" t={r.pre_trend as Term} />
          <CoefRow label="Level change" t={r.level_change as Term} />
          <CoefRow label="Slope change" t={r.slope_change as Term} />
        </tbody>
      </table>
      <p className="meta">
        {`n = ${r.n_pre} pre / ${r.n_post} post`}
        {rsq ? ` · R² ${rsq}` : ""} · Newey–West (HAC) standard errors
      </p>
    </>
  );
}

function FindingCard({ f }: { f: Finding }) {
  const r = f.result ?? {};
  const series = findingSeries(f);
  const intervention = (f.windowSpec?.intervention as string) ?? null;
  const isIts = f.method === "its";
  // Overlay every policy targeting this indicator on the trend chart (policy ↔ outcome).
  const trendEvents: ChartEvent[] = [];
  if (!isIts) {
    const evs =
      (r.policy_events as { title: string; date: string | null }[] | undefined) ??
      (r.policy_event ? [{ title: f.policyTitle ?? "policy event", date: r.policy_event as string }] : []);
    for (const e of evs) {
      if (!e.date) continue;
      const d = new Date(e.date);
      if (!Number.isNaN(d.getTime())) {
        trendEvents.push({
          t: d.getUTCFullYear() + d.getUTCMonth() / 12,
          label: e.date.slice(0, 7),
          title: e.title,
        });
      }
    }
  }
  const trendPolicies = trendEvents.map((e) => e.title);
  // Use the segmented-regression chart for an estimable ITS that carries an
  // intercept (needed to reconstruct the fitted lines); otherwise the plain trend.
  const itsModel =
    isIts && r.status === "ok" && (r as Record<string, unknown>).intercept != null
      ? (r as unknown as ItsModel)
      : null;
  const interventionLabel = intervention ? intervention.slice(0, 7) : null;
  return (
    <section className="panel">
      <h2>
        {f.title} <EvidenceBadge strength={f.evidenceStrength} method={f.method} />
      </h2>
      <p className="meta">
        {f.indicatorCode ? <code className="code">{f.indicatorCode}</code> : null}
        {f.jurisdictionCode ? ` · ${f.jurisdictionCode}` : null}
        {isIts
          ? f.policyTitle
            ? <> · policy: {f.policyTitle}</>
            : null
          : trendPolicies.length > 0
            ? <> · {trendPolicies.length === 1 ? "policy" : "policies"}: {trendPolicies.join(" · ")}</>
            : null}
        {isIts && intervention ? <> · event {intervention}</> : null}
      </p>

      {itsModel && series.length > 1 ? (
        <ItsChart points={series} model={itsModel} interventionLabel={interventionLabel} />
      ) : series.length > 1 ? (
        <TrendChart points={series} direction="higher_is_better" events={trendEvents} />
      ) : null}

      {r.unit ? <p className="meta">Unit: {String(r.unit)}</p> : null}
      {isIts ? <ItsResult r={r} /> : <TrendResult r={r} />}
      {isIts ? <p className="meta"><strong>{DEMONSTRATION_ONLY}</strong></p> : null}

      <p className="meta"><strong>Assumptions.</strong> {f.assumptions}</p>
      <p className="meta"><strong>Limitations.</strong> {f.limitations}</p>
    </section>
  );
}

export default async function Analytics() {
  let findings: Finding[] | null = null;
  let error: string | null = null;
  try {
    findings = await getFindings();
  } catch (e) {
    error = e instanceof Error ? e.message : String(e);
  }

  return (
    <main className="container">
      <p className="eyebrow">
        <Link href="/">← Observatory</Link> · Policy Analytics
      </p>
      <h1>Policy Analytics</h1>
      <p className="lede">
        Policies placed next to outcomes, with the evidence strength of every result stated
        separately from its method. Trends are <strong>descriptive</strong>. Interrupted time
        series are shown as <strong>demonstrations</strong> of the software: listing a design&apos;s
        assumptions makes them visible, it does not establish that they hold, and no result here
        estimates a policy effect.
      </p>

      {error ? (
        <div className="panel error">
          <p>Could not read the database. Compute findings first:</p>
          <pre><code>{"cd pipeline && python -m hapi_pipeline.cli analyze"}</code></pre>
          <p style={{ color: "var(--muted)", fontSize: "0.85rem" }}><code>{error}</code></p>
        </div>
      ) : findings && findings.length > 0 ? (
        findings.map((f) => <FindingCard key={f.id} f={f} />)
      ) : (
        <p style={{ color: "var(--muted)" }}>
          No findings yet — run <code className="code">python -m hapi_pipeline.cli analyze</code>.
        </p>
      )}
    </main>
  );
}
