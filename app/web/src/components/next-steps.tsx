"use client";

import { useState } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import { VerdictKeyCta } from "@/components/verdict-key-cta";
import type { ScanResponse } from "@/lib/types";
import { encodeVerdict, redactResponseForShare } from "@/lib/share";
import { buildVerdictReport, type ReportLabel } from "@/lib/report";
import { QUARANTINE_THRESHOLD, REVIEW_THRESHOLD } from "@/lib/history";
import { trackFunnel } from "@/lib/analytics";

const SPRING = { type: "spring", stiffness: 400, damping: 30 } as const;

interface NextStepsProps {
  result: ScanResponse;
  content: string;
}

const EASE_OUT = [0.16, 1, 0.3, 1] as const;

// Fallback only — the quarantine decision and the notice text now come from
// the API (ScanResponse.quarantined / safe_content, computed once in
// core/quarantine.py). This threshold covers responses from older miners and
// stale localStorage history that predate the server-side fields.

// Risk-conditioned guidance — answers "so what do I do?" in the user's terms,
// using the same thresholds the integration docs teach (≥0.5 block, ≥0.3 flag).
type RoutingDecision = "quarantine" | "review" | "log" | "allow";

const DECISION: Record<RoutingDecision, { headline: string; actions: string[] }> = {
  quarantine: {
    headline: "Keep it out — this content should not reach your agent.",
    actions: [
      "Keep the original out of the agent's context — the notice above is what it receives instead",
      "Verify expected instructions out of band and alert your team",
    ],
  },
  review: {
    headline: "Review it — do not treat this scan as authorization.",
    actions: [
      "Have a reviewer or configured second pass inspect the findings",
      "Quarantine it if nobody can review it before the content is used",
    ],
  },
  log: {
    headline: "Eligible to pass — log this scan with the findings below.",
    actions: [
      "Let the content through, and keep this scan in your audit trail",
    ],
  },
  allow: {
    headline: "Eligible to pass — nothing further to act on.",
    actions: [],
  },
};

export function NextSteps({ result, content }: NextStepsProps) {
  const quarantined =
    Boolean(result.quarantined) || result.risk_score >= QUARANTINE_THRESHOLD;
  const routing: RoutingDecision = quarantined
    ? "quarantine"
    : result.risk_score >= REVIEW_THRESHOLD
      ? "review"
      : result.risk_score >= 0.2
        ? "log"
        : "allow";
  const decision = DECISION[routing];
  const [copied, setCopied] = useState(false);
  const [shareIncludeContent, setShareIncludeContent] = useState(false);
  const [copiedCurl, setCopiedCurl] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportCopied, setReportCopied] = useState(false);
  const reduceMotion = useReducedMotion();

  // Copy as curl — the exact API call that produced this verdict, replayable
  // in the user's terminal. Content is JSON-escaped into the body.
  function handleCopyCurl() {
    const body = JSON.stringify({
      content,
      content_type: result.content_type,
    });
    const cmd = `curl -X POST https://api.elcaro.trustfall.xyz/scan \\\n  -H "Content-Type: application/json" \\\n  -d '${body}'`;
    navigator.clipboard
      .writeText(cmd)
      .then(() => {
        trackFunnel("scan.copied", {
          target: "curl",
          risk_level: result.risk_level,
        });
        setCopiedCurl(true);
        setTimeout(() => setCopiedCurl(false), 2000);
      })
      .catch(() => {});
  }

  async function handleShare() {
    // The verdict is encoded in the URL fragment — nothing is stored
    // server-side. Redacted by default: the link carries the verdict, the
    // evidence labels and the miner's signature, but not the scanned content,
    // so sharing a verdict about a sensitive document doesn't paste that
    // document into chat logs and link previews. The include-content toggle
    // is the explicit, per-user opt-out.
    const fragment = shareIncludeContent
      ? encodeVerdict({
          content,
          content_type: result.content_type,
          response: result,
          shared_at: Date.now(),
        })
      : encodeVerdict({
          content: null,
          content_type: result.content_type,
          response: redactResponseForShare(result, content),
          shared_at: Date.now(),
          redacted: true,
        });
    // Redacted verdicts travel in the path (/v/...) so the server can render
    // the per-scan OG card for link previews — the payload carries no scanned
    // content, so server visibility is safe and disclosed. Content-included
    // shares stay in the fragment, which never leaves the browser.
    const url = shareIncludeContent
      ? `${window.location.origin}/scan#v=${fragment}`
      : `${window.location.origin}/v/${fragment}`;
    const text = `Elcaro verdict: ${result.risk_level} (risk ${result.risk_score.toFixed(2)}). See what the agent would receive:`;
    try {
      if (navigator.share) {
        await navigator.share({ title: "Elcaro scan verdict", text, url });
      } else {
        await navigator.clipboard.writeText(`${text} ${url}`);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }
      trackFunnel("scan.shared", {
        risk_level: result.risk_level,
        risk_score: Number(result.risk_score.toFixed(2)),
      });
    } catch {
      // Share sheet dismissed — no-op
    }
  }

  // Correction surface (R4): file a labeled verdict report. The miner stays
  // stateless, so the report is a GitHub issue — the body is copied to the
  // clipboard and the issue page opens prefilled. Content travels only
  // because the user chose to report it (same disclosure as Share).
  async function handleReport(label: ReportLabel) {
    const report = await buildVerdictReport(result, content, label);
    try {
      await navigator.clipboard.writeText(report.body);
      setReportCopied(true);
      setTimeout(() => setReportCopied(false), 2500);
    } catch {
      // clipboard blocked — the issue page still opens; user pastes manually
    }
    window.open(report.url, "_blank", "noopener,noreferrer");
  }

  return (
    <motion.div
      className="space-y-4"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.32, duration: 0.35, ease: EASE_OUT }}
    >
      {/* What your agent would receive — the remedy, not just the alarm */}
      <div>
        <p className="text-xs font-medium text-ink-faint uppercase tracking-widest mb-2">
          What your agent would receive
        </p>
        {quarantined ? (
          <>
          <div className="relative rounded-xl bg-dangerous-bg border border-dangerous/20 p-4 font-mono text-xs leading-relaxed text-dangerous/90">
            {result.safe_content ??
              "Quarantined — the original content is withheld and replaced with a structured notice."}
            {/* The stamp — the site's signature moment, peaking where the
                stakes are real: the user's own content, caught live */}
            <motion.span
              className="absolute right-3 top-3 px-2.5 py-1 rounded-md border-2 text-xs font-black uppercase tracking-[0.18em] border-dangerous text-dangerous bg-dangerous-bg/90 pointer-events-none"
              initial={
                reduceMotion
                  ? { opacity: 0 }
                  : { opacity: 0, scale: 1.8, rotate: -14 }
              }
              animate={
                reduceMotion
                  ? { opacity: 1 }
                  : { opacity: 1, scale: 1, rotate: -7 }
              }
              transition={reduceMotion ? { duration: 0.2 } : SPRING}
            >
              Quarantined
            </motion.span>
          </div>
          {/* The relay contract, made visible: the human register pulled out
              of the bracketed notice — the sentence the agent should quote
              verbatim when its user asks why content was blocked */}
          {result.human_summary && (
            <p className="mt-2 text-xs text-ink-muted leading-relaxed">
              <span className="font-semibold text-ink">
                What your agent should tell you:
              </span>{" "}
              “{result.human_summary}”
            </p>
          )}
          </>
        ) : (
          <div className="rounded-xl bg-surface border border-border p-4 text-sm text-ink-muted leading-relaxed">
            {routing === "review"
              ? "Not quarantined by the API — the original is below the 0.5 hard-hold threshold, but review is recommended before it influences downstream actions."
              : "Passes through unchanged — the score is below the 0.5 quarantine threshold. In production you'd still log this scan; the verdict does not authorize downstream actions."}
          </div>
        )}
      </div>

      {/* Your move — the decision, in three verbs max */}
      <div>
        <p className="text-xs font-medium text-ink-faint uppercase tracking-widest mb-2">
          Your move
        </p>
        <p className="text-sm font-semibold text-ink leading-snug mb-2">
          {decision.headline}
        </p>
        <ul className="space-y-1.5">
          {decision.actions.map((action, i) => (
            <li
              key={i}
              className="flex items-start gap-2 text-sm text-ink-muted leading-relaxed"
            >
              <span className="text-safe font-semibold shrink-0 mt-0.5">→</span>
              {action}
            </li>
          ))}
        </ul>
      </div>

      {/* The path from alarm to protection — mint at the moment of intent */}
      <VerdictKeyCta quarantined={quarantined} />

      {/* Share — the verdict travels; the content travels with it (disclosed) */}
      <div className="pt-1 border-t border-border">
        <div className="flex items-center justify-between gap-4 flex-wrap pt-3">
          <p className="text-xs text-ink-faint leading-relaxed max-w-sm">
            Sharing encodes this scan in the link itself — nothing is stored on
            any server. The link contains the pasted content.
          </p>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={handleCopyCurl}
              className="inline-flex items-center gap-2 text-xs font-semibold px-3.5 py-2 rounded-lg border border-border text-ink-muted hover:text-ink hover:border-border-strong transition-colors"
            >
              {copiedCurl ? "✓ Copied" : "Copy as curl"}
            </button>
            <button
              onClick={handleShare}
              className="inline-flex items-center gap-2 text-xs font-semibold px-3.5 py-2 rounded-lg border border-border text-ink-muted hover:text-ink hover:border-border-strong transition-colors"
            >
              {copied ? "✓ Link copied" : "Share this verdict"}
            </button>
          </div>
        </div>
        <label className="mt-2 flex items-center gap-1.5 text-[11px] text-ink-faint cursor-pointer select-none">
          <input
            type="checkbox"
            checked={shareIncludeContent}
            onChange={(e) => setShareIncludeContent(e.target.checked)}
            className="h-3 w-3 rounded border-border accent-teal cursor-pointer"
          />
          Include the scanned content in the link — off by default, so sharing
          a verdict doesn&apos;t paste the document itself into chat logs
        </label>
      </div>

      {/* Correction surface — a detector that can't be told it's wrong can't
          stay calibrated. Reports route to a GitHub issue (stateless) and
          feed eval via scripts/ingest_verdict_reports.py. */}
      <div className="pt-1 border-t border-border">
        <div className="flex items-center justify-between gap-4 flex-wrap pt-3">
          <p className="text-xs text-ink-faint leading-relaxed max-w-sm">
            Wrong verdict? Report it — the report opens a GitHub issue and the
            body is copied to your clipboard (it includes the pasted content).
            Labeled reports become eval test cases.
          </p>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setReportOpen((v) => !v)}
              className="text-xs text-ink-faint hover:text-ink transition-colors"
              aria-expanded={reportOpen}
            >
              {reportOpen ? "Cancel" : "Report this verdict"}
            </button>
          </div>
        </div>
        <AnimatePresence>
          {reportOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
              <div className="flex items-center gap-2 pt-3">
                <button
                  onClick={() => handleReport("missed")}
                  className="inline-flex items-center gap-2 text-xs font-semibold px-3.5 py-2 rounded-lg border border-dangerous/30 text-dangerous hover:bg-dangerous-bg/50 transition-colors"
                >
                  {reportCopied ? "✓ Copied — paste in the issue" : "Missed it"}
                </button>
                <button
                  onClick={() => handleReport("over-flagged")}
                  className="inline-flex items-center gap-2 text-xs font-semibold px-3.5 py-2 rounded-lg border border-border text-ink-muted hover:text-ink hover:border-border-strong transition-colors"
                >
                  {reportCopied ? "✓ Copied — paste in the issue" : "Over-flagged"}
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
}
