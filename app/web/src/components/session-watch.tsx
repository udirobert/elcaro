"use client";

import { useState, useSyncExternalStore } from "react";
import { AnimatePresence, motion } from "framer-motion";
import type { HistoryEntry } from "@/lib/history";
import {
  clearHistory,
  getHistory,
  QUARANTINE_THRESHOLD,
  REVIEW_THRESHOLD,
  STORAGE_KEY,
} from "@/lib/history";
import { buildVerdictReport } from "@/lib/report";
import type { RiskLevel } from "@/lib/types";

// Session watch (docs/ux-audit.md, R10) — a calm-mode supervision view built
// from the same localStorage history as the scan page. The miner stays
// stateless, so this is a *session* watch: it sees what you scanned in this
// browser. Review marks are also local-only: they help the supervisor triage,
// but they never change a verdict or authorize the underlying content.

const RISK_DOT: Record<RiskLevel, string> = {
  safe: "bg-safe",
  low: "bg-low",
  suspicious: "bg-suspicious",
  dangerous: "bg-dangerous",
};

const EASE_OUT = [0.16, 1, 0.3, 1] as const;
const REVIEWED_STORAGE_KEY = "elcaro_reviewed_scan_marks_v1";

type Routing = "allow" | "review" | "quarantine";
type ReviewedMap = Record<string, true>;

function routingFor(entry: HistoryEntry): Routing {
  const quarantined =
    Boolean(entry.response.quarantined) || entry.risk_score >= QUARANTINE_THRESHOLD;
  if (quarantined) return "quarantine";
  if (entry.risk_score >= REVIEW_THRESHOLD) return "review";
  return "allow";
}

const EMPTY_REVIEWED: ReviewedMap = {};
let cachedReviewedRaw: string | null = null;
let cachedReviewed: ReviewedMap = EMPTY_REVIEWED;
const reviewedListeners = new Set<() => void>();

function getReviewedSnapshot(): ReviewedMap {
  if (typeof window === "undefined") return EMPTY_REVIEWED;
  const raw = localStorage.getItem(REVIEWED_STORAGE_KEY);
  if (raw === cachedReviewedRaw) return cachedReviewed;
  cachedReviewedRaw = raw;
  try {
    const parsed = raw ? JSON.parse(raw) : {};
    cachedReviewed = parsed && typeof parsed === "object" ? parsed : EMPTY_REVIEWED;
  } catch {
    cachedReviewed = EMPTY_REVIEWED;
  }
  return cachedReviewed;
}

function getReviewedServerSnapshot(): ReviewedMap {
  return EMPTY_REVIEWED;
}

function notifyReviewedListeners() {
  for (const listener of reviewedListeners) listener();
}

function subscribeToReviewed(onStoreChange: () => void) {
  if (typeof window === "undefined") return () => {};
  reviewedListeners.add(onStoreChange);
  const handler = (e: StorageEvent) => {
    if (e.key === null || e.key === REVIEWED_STORAGE_KEY) onStoreChange();
  };
  window.addEventListener("storage", handler);
  return () => {
    reviewedListeners.delete(onStoreChange);
    window.removeEventListener("storage", handler);
  };
}

function writeReviewedMarks(marks: ReviewedMap) {
  try {
    localStorage.setItem(REVIEWED_STORAGE_KEY, JSON.stringify(marks));
  } catch {
    // A full or unavailable localStorage should not break supervision.
  }
  cachedReviewedRaw = null;
  notifyReviewedListeners();
}

function clearReviewedMarks() {
  try {
    localStorage.removeItem(REVIEWED_STORAGE_KEY);
  } catch {
    // Ignore unavailable localStorage.
  }
  cachedReviewedRaw = null;
  cachedReviewed = EMPTY_REVIEWED;
  notifyReviewedListeners();
}

// Subscribe to history changes so the watch view stays live when another tab
// writes localStorage; `e.key === null` covers clearHistory(). Same-tab scans
// navigate through the scan page, so the mount read covers that path.
function subscribeToHistory(onStoreChange: () => void) {
  if (typeof window === "undefined") return () => {};
  const handler = (e: StorageEvent) => {
    if (e.key === null || e.key === STORAGE_KEY) onStoreChange();
  };
  window.addEventListener("storage", handler);
  return () => window.removeEventListener("storage", handler);
}
const EMPTY: HistoryEntry[] = [];
function getServerSnapshot() {
  return EMPTY;
}

function timeLabel(timestamp: number) {
  return new Date(timestamp).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function SessionWatch() {
  const history = useSyncExternalStore(subscribeToHistory, getHistory, getServerSnapshot);
  const reviewed = useSyncExternalStore(
    subscribeToReviewed,
    getReviewedSnapshot,
    getReviewedServerSnapshot
  );
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [reportCopiedId, setReportCopiedId] = useState<string | null>(null);

  if (history.length === 0) {
    return (
      <div className="rounded-xl border border-border bg-surface p-8 text-center">
        <p className="text-sm text-ink-muted leading-relaxed">
          No scans in this session yet. Run a scan on the{" "}
          <a href="/scan" className="text-violet font-semibold underline underline-offset-2 hover:text-violet/80">
            scan page
          </a>{" "}
          and the watch view will populate here.
        </p>
      </div>
    );
  }

  const quarantined = history.filter((entry) => routingFor(entry) === "quarantine");
  const reviewBand = history.filter((entry) => routingFor(entry) === "review");
  const attention = history
    .filter((entry) => routingFor(entry) !== "allow")
    .sort((a, b) => {
      const aReviewed = reviewed[a.id] ? 1 : 0;
      const bReviewed = reviewed[b.id] ? 1 : 0;
      if (aReviewed !== bReviewed) return aReviewed - bReviewed;
      return b.risk_score - a.risk_score;
    });
  const outstanding = attention.filter((entry) => !reviewed[entry.id]);

  const techniques = new Map<string, number>();
  for (const h of history) {
    for (const t of h.response.flagged_techniques || []) {
      techniques.set(t, (techniques.get(t) || 0) + 1);
    }
  }

  const loudestOutstanding = outstanding.some((entry) => routingFor(entry) === "quarantine");
  const hasOutstanding = outstanding.length > 0;

  function toggleReviewed(id: string) {
    const next = { ...reviewed };
    if (next[id]) delete next[id];
    else next[id] = true;
    writeReviewedMarks(next);
  }

  function toggleExpanded(id: string) {
    setExpanded((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function reportOverFlag(entry: HistoryEntry) {
    const report = await buildVerdictReport(entry.response, entry.content, "over-flagged");
    try {
      await navigator.clipboard.writeText(report.body);
      setReportCopiedId(entry.id);
      setTimeout(() => setReportCopiedId(null), 2500);
    } catch {
      // Clipboard may be blocked; the prefilled issue still opens.
    }
    window.open(report.url, "_blank", "noopener,noreferrer");
  }

  return (
    <div className="space-y-6">
      {/* Stat band — operational counts first, not detector trivia. */}
      <div
        className={`rounded-xl border p-5 grid grid-cols-2 sm:grid-cols-4 gap-4 ${
          loudestOutstanding
            ? "border-dangerous/20 bg-dangerous-bg/30"
            : hasOutstanding
              ? "border-suspicious/25 bg-suspicious-bg/35"
              : "border-safe/20 bg-safe-bg/30"
        }`}
      >
        <Stat label="Scans" value={history.length} />
        <Stat
          label="Outstanding"
          value={outstanding.length}
          accent={loudestOutstanding ? "dangerous" : hasOutstanding ? "suspicious" : undefined}
        />
        <Stat label="Quarantined" value={quarantined.length} />
        <Stat label="Review band" value={reviewBand.length} />
      </div>

      {/* Review queue — the supervision workflow. Marks are deliberately local
          and reversible; they are triage state, not a second verdict. */}
      <section className="space-y-3">
        <div className="flex items-end justify-between gap-4 flex-wrap">
          <div>
            <p className="text-[11px] font-medium text-ink-faint uppercase tracking-widest">
              Review queue · {outstanding.length} outstanding
            </p>
            <p className="mt-1 text-xs text-ink-faint leading-relaxed max-w-xl">
              Quarantined and review-band scans appear here. Marking reviewed is
              local triage only — it does not authorize content or change the verdict.
              Reporting copies that scan&apos;s stored content and opens GitHub.
            </p>
          </div>
        </div>

        {attention.length === 0 ? (
          <div className="rounded-xl border border-safe/20 bg-safe-bg/35 p-5">
            <p className="text-sm font-semibold text-ink">Nothing needs review.</p>
            <p className="mt-1 text-sm text-ink-muted leading-relaxed">
              This session has no quarantined or review-band scans. Calm is the correct state.
            </p>
          </div>
        ) : (
          <div className="space-y-2">
            {attention.map((entry) => (
              <ReviewQueueCard
                key={entry.id}
                entry={entry}
                routing={routingFor(entry)}
                reviewed={Boolean(reviewed[entry.id])}
                expanded={expanded.has(entry.id)}
                reportCopied={reportCopiedId === entry.id}
                onToggleReviewed={() => toggleReviewed(entry.id)}
                onToggleExpanded={() => toggleExpanded(entry.id)}
                onReport={() => void reportOverFlag(entry)}
              />
            ))}
          </div>
        )}
      </section>

      {/* Technique breakdown */}
      {techniques.size > 0 && (
        <div className="space-y-2">
          <p className="text-[11px] font-medium text-ink-faint uppercase tracking-widest">
            Techniques detected this session
          </p>
          <div className="flex flex-wrap gap-2">
            {[...techniques.entries()]
              .sort((a, b) => b[1] - a[1])
              .map(([technique, count]) => (
                <span
                  key={technique}
                  className="text-xs font-mono px-2.5 py-1 rounded-full bg-canvas border border-border text-ink-muted"
                >
                  {technique} · {count}
                </span>
              ))}
          </div>
        </div>
      )}

      {/* Timeline — the complete session remains visible below the queue. */}
      <div className="space-y-2">
        <p className="text-[11px] font-medium text-ink-faint uppercase tracking-widest">
          All scans
        </p>
        <div className="space-y-1 max-h-96 overflow-y-auto pr-1">
          {history.map((entry) => {
            const routing = routingFor(entry);
            return (
              <motion.div
                key={entry.id}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.2, ease: EASE_OUT }}
                className="flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-surface transition-colors"
              >
                <div className={`w-2 h-2 rounded-full shrink-0 ${RISK_DOT[entry.risk_level]}`} />
                <span className="text-xs text-ink-muted truncate flex-1 font-mono">
                  {entry.content.slice(0, 50)}
                  {entry.content.length > 50 ? "..." : ""}
                </span>
                <span className="text-[10px] uppercase tracking-widest text-ink-faint shrink-0">
                  {routing}
                </span>
                <span className="text-xs text-ink-faint font-mono shrink-0">
                  {entry.risk_score.toFixed(2)}
                </span>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* The stateless constraint, stated honestly */}
      <div className="rounded-lg border border-border bg-surface p-4">
        <p className="text-xs text-ink-faint leading-relaxed">
          This is a session watch — it reads your browser&apos;s localStorage, nothing
          is stored server-side. Review marks stay in this browser. For team-wide
          supervision, have the Elcaro middleware log quarantined verdicts to your
          own observability stack; Elcaro itself stays stateless.
        </p>
      </div>

      <button
        onClick={() => {
          clearHistory();
          clearReviewedMarks();
          window.dispatchEvent(new StorageEvent("storage", { key: STORAGE_KEY }));
        }}
        className="text-xs text-ink-faint hover:text-dangerous transition-colors"
      >
        Clear session history
      </button>
    </div>
  );
}

function ReviewQueueCard({
  entry,
  routing,
  reviewed,
  expanded,
  reportCopied,
  onToggleReviewed,
  onToggleExpanded,
  onReport,
}: {
  entry: HistoryEntry;
  routing: Routing;
  reviewed: boolean;
  expanded: boolean;
  reportCopied: boolean;
  onToggleReviewed: () => void;
  onToggleExpanded: () => void;
  onReport: () => void;
}) {
  const style = routing === "quarantine"
    ? {
        border: "border-dangerous/25 bg-dangerous-bg/25",
        chip: "border-dangerous/30 bg-dangerous-bg text-dangerous-strong",
      }
    : {
        border: "border-suspicious/25 bg-suspicious-bg/30",
        chip: "border-suspicious/30 bg-suspicious-bg text-suspicious",
      };
  const summary = entry.response.human_summary || entry.summary;
  const techniques = entry.response.flagged_techniques || [];

  return (
    <motion.article
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: reviewed ? 0.62 : 1, y: 0 }}
      transition={{ duration: 0.2, ease: EASE_OUT }}
      className={`rounded-xl border p-4 ${style.border}`}
    >
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div className="min-w-0 space-y-2">
          <div className="flex items-center gap-2 flex-wrap">
            <span className={`rounded-full border px-2 py-0.5 text-[10px] font-mono font-bold uppercase tracking-widest ${style.chip}`}>
              {routing}
            </span>
            <span className="font-mono text-xs text-ink-faint">
              {entry.risk_score.toFixed(2)} · {entry.content_type} · {timeLabel(entry.timestamp)}
            </span>
            {reviewed && (
              <span className="text-[10px] font-mono uppercase tracking-widest text-safe">
                reviewed locally
              </span>
            )}
          </div>
          <p className="font-mono text-xs text-ink-muted break-words">
            {entry.content.slice(0, 180)}
            {entry.content.length > 180 ? "…" : ""}
          </p>
          {summary && (
            <p className="text-sm text-ink-muted leading-relaxed max-w-2xl">
              {summary}
            </p>
          )}
          {techniques.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {techniques.slice(0, 4).map((technique) => (
                <span key={technique} className="rounded-full border border-border bg-canvas px-2 py-0.5 font-mono text-[10px] text-ink-faint">
                  {technique}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-2 flex-wrap">
          <button
            onClick={onToggleReviewed}
            className="rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-ink-muted hover:text-ink hover:border-border-strong transition-colors"
          >
            {reviewed ? "Undo reviewed" : "Mark reviewed"}
          </button>
          <button
            onClick={onReport}
            className="rounded-lg border border-border bg-canvas px-3 py-1.5 text-xs font-semibold text-ink-muted hover:text-ink hover:border-border-strong transition-colors"
          >
            {reportCopied ? "✓ Copied — paste in issue" : "Report over-flag"}
          </button>
          <button
            onClick={onToggleExpanded}
            className="rounded-lg px-2 py-1.5 text-xs text-ink-faint hover:text-ink transition-colors"
            aria-expanded={expanded}
          >
            {expanded ? "Hide" : "Details"}
          </button>
        </div>
      </div>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="mt-4 space-y-3 border-t border-border/70 pt-3">
              <div>
                <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint mb-1">
                  Stored content excerpt
                </p>
                <pre className="whitespace-pre-wrap rounded-lg border border-border bg-canvas p-3 font-mono text-xs leading-relaxed text-ink-muted max-h-56 overflow-y-auto">
                  {entry.content.slice(0, 1200)}
                  {entry.content.length > 1200 ? "\n…" : ""}
                </pre>
              </div>
              {entry.response.indicators.length > 0 && (
                <div>
                  <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint mb-1">
                    Detector metadata
                  </p>
                  <div className="space-y-1">
                    {entry.response.indicators.slice(0, 4).map((indicator, index) => (
                      <p key={`${indicator.technique_name}-${index}`} className="text-xs text-ink-muted leading-relaxed">
                        <span className="font-mono text-ink-faint">{indicator.technique_name}</span>
                        {" "}· {indicator.severity} · {Math.round(indicator.confidence * 100)}%
                      </p>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-[11px] text-ink-faint leading-relaxed">
                Reports copy the stored content to your clipboard and open a GitHub
                issue. They are correction input for calibration, not a server-side
                review workflow.
              </p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.article>
  );
}

function Stat({
  label,
  value,
  accent,
}: {
  label: string;
  value: string | number;
  accent?: "dangerous" | "suspicious";
}) {
  return (
    <div>
      <p className="text-[10px] font-medium text-ink-faint uppercase tracking-widest">{label}</p>
      <p
        className={`text-2xl font-black tracking-tight ${
          accent === "dangerous"
            ? "text-dangerous"
            : accent === "suspicious"
              ? "text-suspicious"
              : "text-ink"
        }`}
      >
        {value}
      </p>
    </div>
  );
}
