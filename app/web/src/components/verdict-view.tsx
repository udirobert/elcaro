"use client";

import { useMemo } from "react";
import Link from "next/link";
import { decodeVerdict } from "@/lib/share";
import { ScanResult } from "@/components/scan-result";

// Recipient surface for shared redacted verdicts. The verdict travels in the
// URL path (so the server can render the per-scan OG card); it carries no
// scanned content — only the verdict, evidence labels, and the miner's
// signature — which is exactly what the recipient sees.
export function VerdictView({ encoded }: { encoded: string }) {
  const verdict = useMemo(() => decodeVerdict(encoded), [encoded]);

  if (!verdict) {
    return (
      <main className="mx-auto max-w-2xl px-6 py-16 space-y-4">
        <h1 className="text-2xl font-black tracking-tight">Verdict unreadable</h1>
        <p className="text-sm text-ink-muted leading-relaxed">
          This link doesn&apos;t carry a valid shared verdict — it may have
          been truncated in transit. Ask the sender to re-copy the full link.
        </p>
        <Link href="/scan" className="text-sm font-semibold text-teal hover:text-teal/80">
          Scan something yourself →
        </Link>
      </main>
    );
  }

  const sharedAt = new Date(verdict.shared_at);

  return (
    <main className="mx-auto max-w-2xl px-6 py-10 space-y-6">
      <div className="space-y-2">
        <p className="text-xs font-mono uppercase tracking-widest text-ink-faint">
          Shared verdict · {sharedAt.toLocaleDateString(undefined, {
            year: "numeric", month: "short", day: "numeric",
          })}
        </p>
        <h1 className="text-2xl font-black tracking-tight">
          What the scan found
        </h1>
        <p className="text-sm text-ink-muted leading-relaxed">
          {verdict.redacted
            ? "The scanned content wasn't included in this link — only the verdict and its evidence labels travel."
            : "This link includes the scanned content."}
          {verdict.response.signature
            ? " The verdict is signed by the scanning miner."
            : ""}
        </p>
      </div>

      <ScanResult result={verdict.response} content={verdict.content ?? ""} />

      <div className="border-t border-border pt-5">
        <Link
          href="/scan"
          className="inline-flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-lg bg-teal text-white hover:bg-teal/90 transition-colors"
        >
          Scan what your agent reads →
        </Link>
      </div>
    </main>
  );
}
