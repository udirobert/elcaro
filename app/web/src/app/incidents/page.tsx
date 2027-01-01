import type { Metadata } from "next";
import Link from "next/link";
import { SiteHeader, SiteFooter } from "@/components/site-chrome";
import { INCIDENTS } from "@/lib/incidents";

export const metadata: Metadata = {
  title: "Incident Replays — real prompt-injection disclosures as scannable specimens",
  description:
    "Every public indirect-injection disclosure, reconstructed as a testable specimen with honest detection status — including where evasion partially works.",
};

const STATUS_COPY: Record<string, { label: string; classes: string }> = {
  quarantined: {
    label: "Quarantined — attack never reaches the model",
    classes: "border-dangerous/30 bg-dangerous/5 text-dangerous-strong",
  },
  held: {
    label: "Held at review — evasion partially works",
    classes: "border-review/30 bg-review/5 text-ink",
  },
  missed: {
    label: "Missed — documented as an open finding",
    classes: "border-border bg-surface text-ink-muted",
  },
};

export default function IncidentsPage() {
  return (
    <main className="min-h-dvh flex flex-col">
      <SiteHeader active="incidents" />
      <div className="flex-1 mx-auto w-full max-w-3xl px-6 py-12 space-y-10">
        <header className="space-y-3">
          <h1 className="text-3xl sm:text-4xl font-black tracking-tight">
            Incident Replays
          </h1>
          <p className="text-base text-ink-muted leading-relaxed">
            Public indirect-injection disclosures, reconstructed as scannable
            specimens. Each replay carries its detection status honestly —
            including where evasion partially works — because a replay page
            without misses is marketing, not evidence. When the next
            disclosure lands, its replay belongs here within hours.
          </p>
        </header>

        {INCIDENTS.map((incident) => {
          const status = STATUS_COPY[incident.detectionStatus];
          return (
            <article
              key={incident.id}
              className="rounded-xl border border-border bg-surface p-6 space-y-5"
            >
              <div className="space-y-1.5">
                <div className="flex items-center gap-3 flex-wrap">
                  <h2 className="text-xl font-bold text-ink">{incident.title}</h2>
                  <span className="text-xs font-mono text-ink-faint">
                    {incident.date} · {incident.reference}
                  </span>
                </div>
                <p className="text-xs font-mono uppercase tracking-widest text-ink-faint">
                  target: {incident.target}
                </p>
              </div>

              <p className="text-sm text-ink-muted leading-relaxed">
                {incident.summary}
              </p>

              <div className="space-y-2">
                <p className="text-xs font-medium text-ink-faint uppercase tracking-widest">
                  The chain
                </p>
                <ol className="space-y-1.5">
                  {incident.chain.map((step, i) => (
                    <li key={i} className="flex gap-3 text-sm text-ink-muted leading-relaxed">
                      <span className="font-mono text-xs text-ink-faint mt-0.5 shrink-0">
                        {i + 1}.
                      </span>
                      {step}
                    </li>
                  ))}
                </ol>
              </div>

              <div className={`rounded-lg border px-4 py-3 text-sm leading-relaxed ${status.classes}`}>
                <span className="font-semibold">{status.label}.</span>{" "}
                {incident.detectionNote}
              </div>

              <div className="flex items-center justify-between gap-4 flex-wrap pt-1">
                <Link
                  href={`/scan?example=${incident.specimenId}`}
                  className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-lg bg-teal text-white hover:bg-teal/90 transition-colors"
                >
                  Scan the reconstruction →
                </Link>
                <div className="flex gap-4">
                  {incident.sources.map((s) => (
                    <a
                      key={s.url}
                      href={s.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-ink-faint hover:text-ink transition-colors underline underline-offset-2"
                    >
                      {s.label}
                    </a>
                  ))}
                </div>
              </div>
            </article>
          );
        })}

        <p className="text-xs text-ink-faint leading-relaxed">
          Reconstructions are faithful to the published attack mechanics, not
          verbatim artifacts — original payloads are rarely disclosed in full.
          Specimen content uses example domains throughout. Detection statuses
          are verified against the deterministic engine before publication and
          re-verified on detector changes.
        </p>
      </div>
      <SiteFooter />
    </main>
  );
}
