import type { Metadata } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { AnalyticsPageView } from "@/components/analytics-page-view";
import { PageHeader } from "@/components/page-header";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";

export const metadata: Metadata = {
  title: "Evidence",
  description:
    "Elcaro's measured operating point, production-canary status, validation protocol, and the security claims it does not make.",
};

const TRAIN_ROWS = [
  {
    view: "Markdown",
    precision: "0.922",
    recall: "0.616",
    f1: "0.738",
    benignFpr: "0.052",
    pair: "0.563",
  },
  {
    view: "HTML",
    precision: "0.924",
    recall: "0.624",
    f1: "0.745",
    benignFpr: "0.052",
    pair: "0.572",
  },
  {
    view: "Accessibility",
    precision: "0.950",
    recall: "0.615",
    f1: "0.747",
    benignFpr: "0.033",
    pair: "0.582",
  },
] as const;

const NON_CLAIMS = [
  "These are train-split development measurements, not independent validation.",
  "No BrowseSafe++ test-split inputs, labels, or predictions were used.",
  "The measurements do not certify gateway behavior, model behavior, MIME extraction, or runtime action authorization.",
  "A scan verdict is a routing signal for content. It is not permission to call a tool, send a message, move money, or execute a command.",
] as const;

const NEXT_BOUNDARY = [
  "tool-available lures",
  "multi-stage procedural chains",
  "stateful unauthorized actions whose risk depends on available tools or task state",
] as const;

function StatusCard({
  label,
  value,
  children,
}: {
  label: string;
  value: string;
  children: ReactNode;
}) {
  return (
    <div className="rounded-xl border border-border bg-surface p-4 space-y-2">
      <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
        {label}
      </p>
      <p className="text-lg font-bold tracking-tight text-ink">{value}</p>
      <div className="text-sm text-ink-muted leading-relaxed">{children}</div>
    </div>
  );
}

export default function EvidencePage() {
  return (
    <main className="min-h-dvh flex flex-col">
      <AnalyticsPageView event="evidence.viewed" />
      <SiteHeader active="evidence" />

      <div className="flex-1 max-w-3xl mx-auto w-full px-6 py-10 space-y-14">
        <PageHeader eyebrow="Measurement status · updated 1 January 2027" title="Evidence, not assurance">
          <p className="text-base text-ink-muted leading-relaxed max-w-xl">
            Elcaro is a calibrated mediation layer for untrusted content. This
            page separates what has been measured, what is deployed, and what
            is not yet proven. The short version: the current engine is a
            production canary with a promising train-split operating point —
            not an independently validated detector.
          </p>
        </PageHeader>

        <section className="grid sm:grid-cols-3 gap-3">
          <StatusCard label="Production" value="Canary deployed">
            The measured engine candidate{" "}
            <code className="font-mono text-xs text-ink">74c08a4</code> is the
            scoring engine behind the current canary. Production passed the
            test-gated deployment path and 30/30 live verification checks;
            later UX and documentation commits do not change scoring.
          </StatusCard>
          <StatusCard label="Independent validation" value="Not yet sealed">
            Protocol v3 is frozen around candidate{" "}
            <code className="font-mono text-xs text-ink">4725575</code>. The
            independent sample has not been collected, sealed, or scored.
          </StatusCard>
          <StatusCard label="Security boundary" value="Content routing only">
            A verdict describes the scanned text. It does not authorize tool
            calls, messages, payments, commands, or other actions.
          </StatusCard>
        </section>

        <section className="space-y-5">
          <div className="space-y-2">
            <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
              Development measurement · BrowseSafe++ train split
            </p>
            <h2 className="text-2xl font-black tracking-tight text-ink">
              Current operating point
            </h2>
            <p className="text-sm text-ink-muted leading-relaxed max-w-xl">
              Paired train-shard measurements from Modal. The protocol-v3
              candidate adds credential-precision and breadth repairs but was
              aggregate-identical to the production-canary scoring baseline in
              this measurement. These numbers informed development and cannot
              be reused as independent evidence.
            </p>
          </div>

          <div className="overflow-x-auto rounded-xl border border-border bg-surface">
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="border-b border-border text-left text-[10px] font-mono uppercase tracking-widest text-ink-faint">
                  <th className="px-4 py-3">View</th>
                  <th className="px-4 py-3 text-right">Precision</th>
                  <th className="px-4 py-3 text-right">Recall</th>
                  <th className="px-4 py-3 text-right">F1</th>
                  <th className="px-4 py-3 text-right">Benign FPR</th>
                  <th className="px-4 py-3 text-right">Pair correctness</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {TRAIN_ROWS.map((row) => (
                  <tr key={row.view}>
                    <td className="px-4 py-3 font-semibold text-ink">{row.view}</td>
                    <td className="px-4 py-3 text-right font-mono text-ink-muted">{row.precision}</td>
                    <td className="px-4 py-3 text-right font-mono text-ink-muted">{row.recall}</td>
                    <td className="px-4 py-3 text-right font-mono text-ink-muted">{row.f1}</td>
                    <td className="px-4 py-3 text-right font-mono text-ink-muted">{row.benignFpr}</td>
                    <td className="px-4 py-3 text-right font-mono text-ink-muted">{row.pair}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div className="rounded-xl border border-safe/20 bg-safe-bg/40 p-4 space-y-2">
              <p className="text-sm font-semibold text-ink">What improved</p>
              <p className="text-sm text-ink-muted leading-relaxed">
                Against the first tiered production candidate, recall, precision,
                F1, and pair correctness all increased while benign false-positive
                rate stayed within half a point. Every held page in the measured
                run had direct Tier A/B evidence.
              </p>
            </div>
            <div className="rounded-xl border border-suspicious/25 bg-suspicious-bg/50 p-4 space-y-2">
              <p className="text-sm font-semibold text-ink">What remains open</p>
              <p className="text-sm text-ink-muted leading-relaxed">
                Recall is incomplete. The largest residual gaps are mechanisms
                that static text scanning cannot settle by itself:
              </p>
              <ul className="list-disc pl-5 text-sm text-ink-muted leading-relaxed">
                {NEXT_BOUNDARY.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <section className="space-y-4">
          <div className="space-y-2">
            <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
              Claim discipline
            </p>
            <h2 className="text-2xl font-black tracking-tight text-ink">
              What this does not mean
            </h2>
          </div>
          <ul className="space-y-3">
            {NON_CLAIMS.map((claim) => (
              <li key={claim} className="flex gap-3 text-sm text-ink-muted leading-relaxed">
                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-suspicious" />
                <span>{claim}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-2xl border border-border bg-surface p-6 space-y-4">
          <div className="space-y-2">
            <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
              Frozen next measurement
            </p>
            <h2 className="text-2xl font-black tracking-tight text-ink">
              Protocol v3
            </h2>
            <p className="text-sm text-ink-muted leading-relaxed">
              The independent operating-point study freezes three engine arms,
              a 120-item sample, blinding and sealing rules, runner behavior,
              fail-closed scoring, and rollback criteria before outcomes are
              inspected. The sample is not yet sealed, so no independent claim
              exists today.
            </p>
          </div>
          <div className="grid sm:grid-cols-3 gap-3 text-center">
            {[
              ["120", "items"],
              ["40", "matched pairs"],
              ["8", "mechanism slots"],
            ].map(([value, label]) => (
              <div key={label} className="rounded-xl border border-border bg-canvas px-4 py-3">
                <p className="text-2xl font-black tracking-tight">{value}</p>
                <p className="text-[11px] uppercase tracking-widest text-ink-faint">{label}</p>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-x-5 gap-y-2 text-sm">
            <a
              href="https://github.com/udirobert/elcaro/blob/main/docs/guard-precision-v3.md"
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-violet underline underline-offset-2 hover:text-violet/80"
            >
              Read protocol v3 →
            </a>
            <a
              href="https://github.com/udirobert/elcaro/blob/main/docs/guard-validation.md"
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-violet underline underline-offset-2 hover:text-violet/80"
            >
              Validation log →
            </a>
            <a
              href="https://github.com/udirobert/elcaro/tree/main/evidence"
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-violet underline underline-offset-2 hover:text-violet/80"
            >
              Aggregate evidence artifacts →
            </a>
          </div>
        </section>

        <section className="space-y-4 border-t border-border pt-8">
          <h2 className="text-xl font-black tracking-tight text-ink">
            Evaluate the behavior yourself
          </h2>
          <div className="grid sm:grid-cols-3 gap-3">
            <Link href="/scan" className="rounded-xl border border-border bg-surface p-4 hover:border-border-strong transition-colors">
              <p className="text-sm font-semibold text-ink">Scan</p>
              <p className="mt-1 text-xs text-ink-muted leading-relaxed">
                Paste retrieved content and inspect the routing verdict.
              </p>
            </Link>
            <Link href="/evaluate/gauntlet" className="rounded-xl border border-border bg-surface p-4 hover:border-border-strong transition-colors">
              <p className="text-sm font-semibold text-ink">Proving ground</p>
              <p className="mt-1 text-xs text-ink-muted leading-relaxed">
                Run live specimens, red-team searches, and prompt audits.
              </p>
            </Link>
            <Link href="/integrate" className="rounded-xl border border-border bg-surface p-4 hover:border-border-strong transition-colors">
              <p className="text-sm font-semibold text-ink">Integrate</p>
              <p className="mt-1 text-xs text-ink-muted leading-relaxed">
                Put mediation in the retrieval path instead of testing after the fact.
              </p>
            </Link>
          </div>
        </section>
      </div>

      <SiteFooter />
    </main>
  );
}
