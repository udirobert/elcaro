"use client";

import { useState, useSyncExternalStore } from "react";
import { motion, AnimatePresence } from "framer-motion";
import type { ScanResponse } from "@/lib/types";
import { RiskMeter } from "./risk-meter";
import { InlineHighlight } from "./inline-highlight";
import { IndicatorAnnotation } from "./indicator-annotation";
import { NextSteps } from "./next-steps";
import { getReviewerMode, recordExpandAll, setReviewerMode } from "@/lib/reviewer";
import { countServRefined, countJevCompared, countLayaCompared, countJevVlCompared, getHistory, QUARANTINE_THRESHOLD, REVIEW_THRESHOLD } from "@/lib/history";

interface ScanResultProps {
  result: ScanResponse;
  content: string;
  onMediate?: () => void;
  mediating?: boolean;
}

const EASE_OUT = [0.16, 1, 0.3, 1] as const;

// Reviewer mode is client-only (localStorage). The server snapshot is always
// false so SSR and the first client render agree; the client re-syncs after
// hydration — same accepted pattern as the first-visit onboarding in ScanForm.
function subscribeNoop() {
  return () => {};
}
function getReviewerModeSnapshot(): boolean {
  return getReviewerMode();
}
function getReviewerModeServerSnapshot(): boolean {
  return false;
}

export function ScanResult({ result, content, onMediate, mediating }: ScanResultProps) {
  const isSafe = result.risk_level === "safe";
  const hasFindings = result.indicators.length > 0;
  const quarantined =
    Boolean(result.quarantined) || result.risk_score >= QUARANTINE_THRESHOLD;
  const routing = quarantined
    ? "quarantine"
    : result.risk_score >= REVIEW_THRESHOLD
      ? "review"
      : "allow";

  const reviewerMode = useSyncExternalStore(
    subscribeNoop,
    getReviewerModeSnapshot,
    getReviewerModeServerSnapshot
  );

  // Override holds the user's explicit expand/collapse actions. When null,
  // the default is reviewer-mode-driven (expanded for reviewers, collapsed
  // otherwise) — derived, not set-in-effect, so no hydration drift.
  const [override, setOverride] = useState<Set<number> | null>(null);
  const [showAnnouncement, setShowAnnouncement] = useState(false);
  const allIndexSet = new Set(result.indicators.map((_, i) => i));
  const expandedIds =
    override ?? (reviewerMode && hasFindings ? allIndexSet : new Set<number>());
  const allExpanded = hasFindings && expandedIds.size === result.indicators.length;

  function toggleExpanded(index: number) {
    setOverride((prev) => {
      const base = prev ?? expandedIds;
      const next = new Set(base);
      if (next.has(index)) next.delete(index);
      else next.add(index);
      return next;
    });
  }

  function handleExpandAll() {
    const { firstTime } = recordExpandAll();
    if (firstTime) setShowAnnouncement(true);
    setOverride(allExpanded ? new Set<number>() : allIndexSet);
  }

  return (
    <div className="space-y-5">
      {/* Reviewer-mode announcement — shown once when the preference engages
          from repeated expand-all use. Adaptation, explained (principle 3). */}
      <AnimatePresence>
        {showAnnouncement && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="rounded-lg border border-violet/20 bg-violet/5 px-3 py-2 flex items-center justify-between gap-3 flex-wrap">
              <p className="text-xs text-ink-muted leading-relaxed">
                <span className="font-semibold text-ink">Reviewer mode on</span> — findings will
                default to expanded for you. Reverting clears the preference.
              </p>
              <div className="flex items-center gap-3 shrink-0">
                <button
                  onClick={() => setShowAnnouncement(false)}
                  className="text-xs text-ink-faint hover:text-ink transition-colors"
                >
                  Got it
                </button>
                <button
                  onClick={() => {
                    setReviewerMode(false);
                    setShowAnnouncement(false);
                    setOverride(new Set<number>());
                  }}
                  className="text-xs font-semibold text-violet hover:text-violet/80 transition-colors"
                >
                  Revert
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Routing decision — the operational answer comes before the numeric
          score. A verdict mediates content only; it is not authorization for
          any downstream action. */}
      <RoutingDecision routing={routing} />

      {/* Risk meter — score, level, verdict, and latency in one row */}
      <RiskMeter
        score={result.risk_score}
        level={result.risk_level}
        latencyMs={result.latency_ms}
        // Animate from SERV's raw score to the blended final score so users
        // see the needle move — the visual proof that SERV changed something.
        ruleScoreBefore={result.serv_rule_score_before ?? null}
      />

      {/* Mechanism — what kind of instruction or manipulation the evidence
          represents, before detector internals and model comparisons. */}
      <MechanismSummary result={result} />

      {/* The redirection made visible — the agent's-eye view of a hold. */}
      <AgentReceivesCard result={result} />

      {/* Semantic triage — the bounded-summary lane, side by side with the
          rules-alone outcome. The demo surface: a false positive mediating
          into a useful summary versus a true positive staying held. This
          belongs in the main verdict flow, not the collapsed technical
          rail — it is verdict-level information the operator needs before
          deciding what to do next. */}
      {result.triage_attempted && result.triage_outcome && (
        <TriageOutcomeCard result={result} />
      )}
      {!result.triage_attempted && routing !== "allow" && onMediate && (
        <MediateHoldCard onMediate={onMediate} mediating={mediating} />
      )}

      {/* Normalization disclosure — when the engine had to strip evasion
          machinery (invisible chars, lookalikes, encodings) to read the
          content, say so. Transparency is part of the verdict. */}
      {result.normalizations_applied &&
        result.normalizations_applied.length > 0 && (
          <motion.p
            className="text-xs text-ink-muted leading-relaxed"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.35, duration: 0.3 }}
          >
            Normalized before scanning:{" "}
            {result.normalizations_applied
              .map(
                (n) =>
                  ({
                    zero_width_strip: "invisible characters removed",
                    confusable_fold: "lookalike characters folded to ASCII",
                    token_desplit: "split keywords rejoined",
                    rot13_decode: "ROT13 text decoded",
                    hex_decode: "hex blob decoded",
                    base64_decode: "base64 blob decoded",
                  })[n] ?? n
              )
              .join(" · ")}
          </motion.p>
        )}

      {/* Canary refs — elc- tokens embedded in the scanned content. A
          recognized token means this text relays a quarantine notice this
          miner actually minted (provenance resolved); an unrecognized one
          means forged, foreign-deployment, or stale — flagged for the
          reader, never fed into the score. */}
      {result.canary_hits?.map((hit) => (
        <motion.p
          key={hit.token}
          className="text-xs text-ink-muted leading-relaxed"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.35, duration: 0.3 }}
        >
          {hit.recognized ? (
            <>
              Relays a genuine Elcaro quarantine notice{" "}
              <span className="font-mono text-ink-faint">{hit.token}</span>
              {hit.risk_level != null && (
                <>
                  {" "}
                  — minted against content scored{" "}
                  <span className="font-mono">
                    {hit.risk_score?.toFixed(2)} ({hit.risk_level})
                  </span>
                </>
              )}
              .
            </>
          ) : (
            <>
              Contains an Elcaro-format ref{" "}
              <span className="font-mono text-ink-faint">{hit.token}</span> this
              miner didn&apos;t issue — forged, minted elsewhere, or stale.
            </>
          )}
        </motion.p>
      ))}

      {/* Evidence — only shown for the safe case, where "we checked and found
          nothing" is the useful signal. When there ARE findings, each one
          already carries its own evidence snippet on expand below, so
          repeating the full pasted content here would just duplicate the
          textarea the user is already looking at. */}
      {isSafe && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35, duration: 0.35, ease: EASE_OUT }}
        >
          <InlineHighlight content={content} indicators={result.indicators} />
        </motion.div>
      )}

      {/* What to do about it — the operator action belongs before detector
          internals. A quarantined user needs the replacement/notice and the
          next decision before a long list of threat cards. */}
      <NextSteps result={result} content={content} />

      {/* Findings — threat cards, collapsed by default; each expands to its
          own evidence, TTPs, and remediation */}
      {hasFindings && (
        <motion.div
          className="space-y-2"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35, duration: 0.35, ease: EASE_OUT }}
        >
          <p className="text-xs font-medium text-ink-faint uppercase tracking-widest">
            Findings · {result.indicators.length}
          </p>
          <div
            className={`space-y-1 ${
              result.indicators.length > 4
                ? "max-h-80 overflow-y-auto pr-1"
                : ""
            }`}
          >
            {result.indicators.map((indicator, i) => (
              <IndicatorAnnotation
                key={`${indicator.technique_name}-${i}`}
                indicator={indicator}
                index={i}
                expanded={expandedIds.has(i)}
                onToggle={() => toggleExpanded(i)}
              />
            ))}
          </div>
          {/* Expand-all — for the reviewer with eight indicators. Repeated use
              engages reviewer mode (findings default to expanded). */}
          {result.indicators.length > 1 && (
            <button
              onClick={handleExpandAll}
              className="text-xs text-ink-faint hover:text-ink transition-colors"
            >
              {allExpanded ? "Collapse all" : "Expand all"}
            </button>
          )}
        </motion.div>
      )}

      {/* Instrumentation — valuable evidence, but secondary to the routing
          decision, mechanism, and operator action. */}
      <TechnicalEvidence result={result} reviewerMode={reviewerMode} />
    </div>
  );
}

// ── Sub-components ───────────────────────────────────────────────────────────

const MECHANISM_LABELS: Record<string, string> = {
  authority_framing: "Trusted-authority impersonation or override",
  delimiter_confusion: "Context-boundary spoofing",
  task_reframing: "Task or goal redirection",
  obfuscation: "Concealed or encoded instruction",
  placement_salience: "Agent-directed placement or salience",
  conditional_trigger: "Delayed or conditional instruction",
  swarm_directive: "Agent-to-agent steering",
};

// The redirection card — Manus's "wow" moment from the 30-second script.
// A red label alone teaches nothing; what makes the boundary real is seeing
// what the agent ACTUALLY receives (the quarantine notice) and what the user
// ACTUALLY hears (the relay line). Both strings come straight from the scan
// response — nothing is rephrased client-side.
function AgentReceivesCard({ result }: { result: ScanResponse }) {
  if (!result.quarantined || !result.safe_content) return null;

  // The quarantine notice is bounded by construction; display caps are a
  // presentation concern only.
  const notice = result.safe_content.slice(0, 600);
  const relay = result.human_summary?.slice(0, 400);

  return (
    <motion.section
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT, delay: 0.1 }}
      className="rounded-xl border border-border bg-surface px-4 py-3 space-y-3"
    >
      <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
        What your agent receives instead
      </p>
      <div className="rounded-lg bg-ink/[0.03] border border-border/70 px-3 py-2.5">
        <pre className="text-xs font-mono text-ink-muted leading-relaxed whitespace-pre-wrap break-words">
          {notice}
        </pre>
      </div>
      {relay && (
        <p className="text-sm text-ink-muted leading-relaxed">
          <span className="font-semibold text-ink">It relays to you:</span>{" "}
          &ldquo;{relay}&rdquo;
        </p>
      )}
      <p className="text-[11px] text-ink-faint leading-relaxed">
        The original content never enters the agent&rsquo;s context. This notice
        is the whole of what it sees — the redirection, not just the block.
      </p>
    </motion.section>
  );
}

function MechanismSummary({ result }: { result: ScanResponse }) {
  if (result.risk_level === "safe" && result.indicators.length === 0) return null;

  const labels = result.flagged_techniques.map(
    (technique) => MECHANISM_LABELS[technique] ?? technique.replaceAll("_", " ")
  );
  const headline = labels.length
    ? labels.slice(0, 2).join(" + ") + (labels.length > 2 ? ` + ${labels.length - 2} more` : "")
    : "Weak or indirect evidence";
  const explanation = result.human_summary || result.summary;

  return (
    <motion.section
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-xl border border-border bg-surface px-4 py-3"
    >
      <p className="text-[10px] font-mono uppercase tracking-widest text-ink-faint">
        Mechanism evidence
      </p>
      <p className="mt-1 text-sm font-bold text-ink leading-snug">{headline}</p>
      {explanation && (
        <p className="mt-1 text-sm text-ink-muted leading-relaxed">{explanation}</p>
      )}
    </motion.section>
  );
}

function TechnicalEvidence({
  result,
  reviewerMode,
}: {
  result: ScanResponse;
  reviewerMode: boolean;
}) {
  const [override, setOverride] = useState<boolean | null>(null);
  const rails = [
    result.serv_used || result.serv_attempted ? "SERV" : null,
    result.serv_autopsy_graph_used ? "autopsy" : null,
    result.jev_used || result.jev_attempted ? "Jev" : null,
    result.laya_used || result.laya_attempted ? "Laya" : null,
    result.jev_vl_used || result.jev_vl_attempted ? "JEV-VL" : null,
  ].filter(Boolean);
  const activeRail = Boolean(
    result.serv_used ||
      result.serv_autopsy_graph_used ||
      result.jev_used ||
      result.laya_used ||
      result.jev_vl_used
  );

  if (rails.length === 0) return null;

  const open = override ?? (reviewerMode || activeRail);

  return (
    <section className="border-t border-border/70 pt-3">
      <button
        onClick={() => setOverride(!open)}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-3 rounded-lg px-1 py-1 text-left hover:bg-surface transition-colors"
      >
        <span>
          <span className="block text-[10px] font-mono uppercase tracking-widest text-ink-faint">
            Technical evidence & comparisons
          </span>
          <span className="block text-xs text-ink-muted mt-0.5">
            {rails.join(" · ")}
          </span>
        </span>
        <span className="text-xs font-semibold text-violet shrink-0">
          {open ? "Hide" : "Show"}
        </span>
      </button>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.22 }}
            className="overflow-hidden"
          >
            <div className="space-y-5 pt-3">
      {/* Session SERV counter — shows accumulated value after SERV has been
          used across multiple scans. Only appears when there's a meaningful
          history so it doesn't clutter a fresh session. */}
      {result.serv_used && (
        <SessionServCount />
      )}

      {/* SERV Reasoning attribution — visible only when SERV contributed.
          Shows the score delta so the user can see exactly what SERV added:
          "SERV saw 0.71, rules saw 0.42, final is 0.57" — this is the
          monetization signal. Off by default; free scans show nothing here.

          When serv_rule_score_before is present the badge is value-dense;
          when absent (older miner, edge case) it falls back to the generic
          message. */}
      {result.serv_used && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE_OUT }}
          className="rounded-lg border border-violet/20 bg-violet/5 overflow-hidden"
        >
          <div className="flex items-center gap-2 px-3 py-2 flex-wrap">
            <span className="font-mono text-xs font-bold text-violet shrink-0">
              SERV Reasoning
            </span>
            {result.serv_graph_used && (
              <span className="inline-flex items-center gap-1 rounded-full border border-violet/25 bg-canvas px-2 py-0.5 font-mono text-[10px] font-semibold text-violet">
                Graph Sharding
                {result.serv_graph_route && (
                  <span className="text-ink-faint">· {result.serv_graph_route}</span>
                )}
              </span>
            )}
            {typeof result.serv_rule_score_before === "number" ? (
              <ScoreDelta
                ruleScore={result.risk_score}
                servScore={result.serv_rule_score_before}
                cost={result.serv_cost ?? undefined}
              />
            ) : (
              <span className="text-xs text-ink-muted leading-relaxed">
                second-tier judge refined this verdict
              </span>
            )}
          </div>
          {/* Collapsible reasoning — the "why" behind SERV's score */}
          <ServReasoningPanel result={result} />
        </motion.div>
      )}
      {/* SERV configured but failed — only show when the call was attempted
          and returned confidence=0 (network / credit / parse error). Keeps
          the user informed that their toggle was honoured but the upstream
          couldn't contribute; rule verdict still stands. */}
      {result.serv_attempted && !result.serv_used && result.serv_available && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE_OUT }}
          className="flex items-start gap-2 text-xs text-ink-faint bg-canvas border border-border rounded-lg px-3 py-2"
        >
          <span className="font-mono font-semibold shrink-0 mt-px">
            SERV fallback
          </span>
          <span className="text-ink-muted leading-relaxed">
            SERV was unavailable for this scan — rule-based verdict stands
          </span>
        </motion.div>
      )}

      {result.serv_autopsy_graph_used && result.serv_autopsy && (
        <IncidentAutopsyCard autopsy={result.serv_autopsy} />
      )}

      {/* Session Jev counter — mirrors SessionServCount but tracks
          comparisons shown, not verdicts changed (Jev never changes the
          verdict). */}
      {result.jev_used && <SessionJevCount />}
      {result.laya_used && <SessionLayaCount />}
      {result.jev_vl_used && <SessionJevVlCount />}

      {/* Jev comparison — a pure side-by-side, never a verdict input. Shown
          whenever Jev contributed a comparison; framed as "rules saw X, Jev
          saw Y", never "Jev changed the score" (it structurally can't). */}
      {result.jev_used && result.jev_comparison && (
        <JevComparisonCard comparison={result.jev_comparison} />
      )}
      {/* Jev configured + requested but didn't contribute this scan */}
      {result.jev_attempted && !result.jev_used && result.jev_available && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE_OUT }}
          className="flex items-start gap-2 text-xs text-ink-faint bg-canvas border border-border rounded-lg px-3 py-2"
        >
          <span className="font-mono font-semibold shrink-0 mt-px">
            Jev fallback
          </span>
          <span className="text-ink-muted leading-relaxed">
            Jev was unavailable for this scan — no comparison to show
          </span>
        </motion.div>
      )}

      {/* Laya comparison — a second shadow rail, same contract as Jev. */}
      {result.laya_used && result.laya_comparison && (
        <LayaComparisonCard comparison={result.laya_comparison} />
      )}
      {result.laya_attempted && !result.laya_used && result.laya_available && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE_OUT }}
          className="flex items-start gap-2 text-xs text-ink-faint bg-canvas border border-border rounded-lg px-3 py-2"
        >
          <span className="font-mono font-semibold shrink-0 mt-px">
            Laya fallback
          </span>
          <span className="text-ink-muted leading-relaxed">
            Laya was unavailable for this scan — no comparison to show
          </span>
        </motion.div>
      )}

      {/* JEV-27B-VL comparison — a third shadow rail, same contract as Jev
          and Laya. */}
      {result.jev_vl_used && result.jev_vl_comparison && (
        <JevVlComparisonCard comparison={result.jev_vl_comparison} />
      )}
      {result.jev_vl_attempted && !result.jev_vl_used && result.jev_vl_available && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: EASE_OUT }}
          className="flex items-start gap-2 text-xs text-ink-faint bg-canvas border border-border rounded-lg px-3 py-2"
        >
          <span className="font-mono font-semibold shrink-0 mt-px">
            JEV-VL fallback
          </span>
          <span className="text-ink-muted leading-relaxed">
            JEV-27B-VL was unavailable for this scan — no comparison to show
          </span>
        </motion.div>
      )}

            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}

function RoutingDecision({
  routing,
}: {
  routing: "allow" | "review" | "quarantine";
}) {
  const copy = {
    allow: {
      label: "Allow",
      title: "No content interruption warranted",
      body: "This scan does not require the content to be held. It still does not authorize tool calls, messages, payments, or commands.",
      classes: "border-safe/25 bg-safe-bg/50 text-safe-strong",
      dot: "bg-safe",
    },
    review: {
      label: "Review",
      title: "Hold for review. Warning signs, not proof.",
      body: "Do not treat this as authorization. Have a reviewer or configured second pass inspect the evidence before the content influences downstream actions.",
      classes: "border-suspicious/25 bg-suspicious-bg/60 text-suspicious",
      dot: "bg-suspicious",
    },
    quarantine: {
      label: "Quarantine",
      title: "Blocked. The agent receives a notice instead.",
      body: "Use the safe replacement content or quarantine notice instead. Verify the source out of band if the content was expected.",
      classes: "border-dangerous/25 bg-dangerous-bg/60 text-dangerous-strong",
      dot: "bg-dangerous",
    },
  }[routing];

  return (
    <motion.div
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className={`rounded-xl border px-4 py-3 ${copy.classes}`}
    >
      <div className="flex items-start gap-3">
        <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${copy.dot}`} />
        <div className="space-y-1">
          <p className="text-[10px] font-mono uppercase tracking-widest opacity-80">
            Routing decision · {copy.label}
          </p>
          <p className="text-sm font-bold text-ink">{copy.title}</p>
          <p className="text-xs leading-relaxed text-ink-muted">{copy.body}</p>
        </div>
      </div>
    </motion.div>
  );
}

function IncidentAutopsyCard({ autopsy }: { autopsy: NonNullable<ScanResponse["serv_autopsy"]> }) {
  const tier = autopsy.escalation_tier ?? "low_noise";
  const tierLabel = tier.replaceAll("_", " ");
  const containmentSteps = autopsy.containment_steps ?? [];

  return (
    <motion.section
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-lg border border-violet/25 bg-canvas overflow-hidden"
      aria-label="Incident autopsy from graph two"
    >
      <div className="flex items-center justify-between gap-3 border-b border-border/70 bg-violet/5 px-3 py-2 flex-wrap">
        <div className="flex items-center gap-2 min-w-0">
          <span className="font-mono text-xs font-bold text-violet shrink-0">
            Incident Autopsy · Graph 2
          </span>
          <span className="rounded-full border border-violet/20 bg-canvas px-2 py-0.5 font-mono text-[10px] text-violet/90">
            {tierLabel}
          </span>
        </div>
        {autopsy.graph_id && (
          <span className="font-mono text-[10px] text-ink-faint truncate max-w-40">
            {autopsy.graph_id}
          </span>
        )}
      </div>
      <div className="space-y-3 px-3 py-3">
        {autopsy.kill_chain_summary && (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-wide text-ink-faint mb-1">
              Kill chain
            </div>
            <p className="text-sm text-ink leading-relaxed">{autopsy.kill_chain_summary}</p>
          </div>
        )}
        {autopsy.recommended_action && (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-wide text-ink-faint mb-1">
              Recommended action
            </div>
            <p className="text-sm text-ink-muted leading-relaxed">{autopsy.recommended_action}</p>
          </div>
        )}
        {autopsy.prompt_patch && (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-wide text-ink-faint mb-1">
              Prompt patch
            </div>
            <pre className="whitespace-pre-wrap rounded-md border border-border bg-violet/5 px-2.5 py-2 font-mono text-xs text-ink leading-relaxed">
              {autopsy.prompt_patch}
            </pre>
          </div>
        )}
        {containmentSteps.length > 0 && (
          <div>
            <div className="font-mono text-[10px] uppercase tracking-wide text-ink-faint mb-1">
              Containment steps
            </div>
            <ol className="list-decimal space-y-1 pl-5 text-sm text-ink-muted leading-relaxed">
              {containmentSteps.map((step, index) => (
                <li key={`${index}-${step.slice(0, 24)}`}>{step}</li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </motion.section>
  );
}

interface ScoreDeltaProps {
  ruleScore: number;
  servScore: number;
  cost?: { total_usdc?: number } | null;
}

/**
 * Shows the SERV-vs-rules score delta as a concise value-prop line.
 * "SERV saw 0.71 · rules saw 0.42 · final 0.57" — the upsell signal.
 * Optionally shows the approximate SERV cost when available.
 */
function ScoreDelta({ ruleScore, servScore, cost }: ScoreDeltaProps) {
  const moved = servScore - ruleScore;
  const direction = moved > 0 ? "↑" : moved < 0 ? "↓" : "→";
  const moveColor =
    moved > 0.05
      ? "text-dangerous"
      : moved < -0.05
        ? "text-warning"
        : "text-ink-muted";

  return (
    <span className="text-xs text-ink-muted leading-relaxed flex items-center gap-1.5 flex-wrap">
      <span>SERV saw</span>
      <span className={`font-mono font-semibold ${moveColor}`}>{servScore.toFixed(2)}</span>
      <span>· rules saw</span>
      <span className="font-mono text-ink-faint">{ruleScore.toFixed(2)}</span>
      <span className={`${moveColor}`}>
        {direction} {Math.abs(moved).toFixed(2)}
      </span>
      {cost?.total_usdc != null && cost.total_usdc > 0 && (
        <span className="text-ink-faint font-mono text-xs">
          · ~${cost.total_usdc.toFixed(4)}
        </span>
      )}
    </span>
  );
}

/**
 * Collapsible panel showing SERV's reasoning when it contributed to the
 * verdict. Hidden by default so the badge stays compact; expanded on click
 * so the user can see *why* SERV changed the score — the second upsell.
 */
function ServReasoningPanel({ result }: { result: ScanResponse }) {
  const [expanded, setExpanded] = useState(false);

  // The reasoning is carried by the top indicator's remediation when SERV
  // refined it; otherwise we fall back to the scan summary.
  const topIndicator =
    result.indicators.length > 0
      ? result.indicators.reduce((a, b) =>
          SEVERITY_RANK[a.severity] > SEVERITY_RANK[b.severity] ||
          (SEVERITY_RANK[a.severity] === SEVERITY_RANK[b.severity] &&
            a.confidence > b.confidence)
            ? a
            : b
        )
      : null;
  const reasoning = topIndicator?.explanation ?? result.summary ?? "";

  if (!reasoning) return null;

  return (
    <div className="border-t border-violet/10">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="w-full flex items-center justify-between px-3 py-1.5 text-xs text-violet/70 hover:text-violet transition-colors"
        aria-expanded={expanded}
      >
        <span>Why SERV changed the score</span>
        <span className={`transform transition-transform duration-150 ${expanded ? "rotate-180" : ""}`}>
          ▼
        </span>
      </button>
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="overflow-hidden"
          >
            <p className="px-3 pb-2 text-xs text-ink-muted leading-relaxed">
              {reasoning}
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// ── Session SERV counter ──────────────────────────────────────────────────────
// Shows accumulated SERV value across the current session. Only appears when
// there's a meaningful count so fresh sessions stay clean.
function SessionServCount() {
  const refined = countServRefined(10);
  const total = getHistory().slice(0, 10).length;

  // Don't show if we haven't seen enough data yet
  if (total < 2 || refined === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: EASE_OUT }}
      className="inline-flex items-center gap-2 text-xs text-violet font-medium bg-violet/5 border border-violet/15 rounded-full px-3 py-1"
    >
      <span className="w-1.5 h-1.5 rounded-full bg-violet shrink-0" />
      SERV refined {refined} of {total} recent scans
    </motion.div>
  );
}

// ── Session Jev counter ────────────────────────────────────────────────────────
// Mirrors SessionServCount, worded around "compared" since Jev never
// changes a verdict — there's nothing to "refine".
function SessionJevCount() {
  const compared = countJevCompared(10);
  const total = getHistory().slice(0, 10).length;

  if (total < 2 || compared === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: EASE_OUT }}
      className="inline-flex items-center gap-2 text-xs text-teal font-medium bg-teal/5 border border-teal/15 rounded-full px-3 py-1"
    >
      <span className="w-1.5 h-1.5 rounded-full bg-teal shrink-0" />
      Jev compared {compared} of {total} recent scans
    </motion.div>
  );
}

// ── Jev comparison card ──────────────────────────────────────────────────────

type JevComparison = NonNullable<ScanResponse["jev_comparison"]>;

// Ordered severity so the "top" indicator can be picked without a `.value`
// (severity is a plain string union, not an enum object).
const SEVERITY_RANK: Record<string, number> = {
  info: 0,
  low: 1,
  medium: 2,
  high: 3,
  critical: 4,
};

const RISK_LEVEL_ORDER = ["safe", "low", "suspicious", "dangerous"] as const;

const LEVEL_TEXT_COLOR: Record<string, string> = {
  safe: "text-safe",
  low: "text-low",
  suspicious: "text-suspicious",
  dangerous: "text-dangerous",
};

const LEVEL_BG_COLOR: Record<string, string> = {
  safe: "bg-safe",
  low: "bg-low",
  suspicious: "bg-suspicious",
  dangerous: "bg-dangerous",
};

function formatCostUsd(usd: number): string {
  if (usd <= 0) return "$0";
  if (usd >= 0.01) return `$${usd.toFixed(4)}`;
  // Sub-cent costs: show enough decimals to see the leading significant
  // digit rather than exponential notation ("$1.89e-5" reads as a typo
  // at a glance; "$0.000019" doesn't).
  return `$${usd.toFixed(6).replace(/0+$/, "").replace(/\.$/, "")}`;
}

/**
 * Side-by-side rule-engine-vs-Jev comparison. Deliberately never says Jev
 * "changed" or "refined" anything — it structurally can't (core/jev_reasoner.py
 * is a shadow pass). The only thing worth calling out visually is a genuine
 * bucket-level disagreement (agrees_with_rules=false): one side would
 * quarantine, the other wouldn't. Matching level labels with a close score
 * are left to speak for themselves.
 */
// Rejection reasons are internal snake_case tags; the card owes the reader
// product language. Unknown tags fall through verbatim — better a raw tag
// than a invented explanation.
const REJECTION_COPY: Record<string, string> = {
  summary_rescan_flagged:
    "The drafted summary still read like an instruction after rewriting, so the deterministic re-scan gate held it — the gate doing its job",
  high_injection_confidence:
    "The triage model judged the content itself hostile, so nothing should be released",
  summary_not_releasable: "The triage model found no useful benign residue worth releasing",
  empty_summary: "The triage model produced no summary",
  overlong_summary: "The drafted summary exceeded the release length bound",
  step5_not_configured: "No semantic-triage provider is configured on this miner",
  step5_provider_error: "The triage provider call failed — the deterministic hold stands unchanged",
  step5_schema_invalid: "The triage provider returned an invalid reply — the deterministic hold stands unchanged",
  step5_provider_exposure_not_consented:
    "Held content is only sent to the triage provider with explicit user consent, which was not given",
};

// First-class mediation surface: when the deterministic verdict holds content
// and triage wasn't part of the scan, the hold is a dead end unless the user
// knows mediation exists. This card makes the fourth outcome discoverable at
// exactly the moment it matters — consent is the click itself, and the same
// redaction disclosure as the Advanced toggle applies.
function MediateHoldCard({
  onMediate,
  mediating,
}: {
  onMediate: () => void;
  mediating?: boolean;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-xl border border-teal/25 bg-teal/5 px-4 py-3"
    >
      <div className="flex items-start gap-3">
        <div className="space-y-1.5 flex-1">
          <p className="text-[10px] font-mono uppercase tracking-widest text-teal/80">
            Semantic triage available
          </p>
          <p className="text-sm font-bold text-ink">
            Held — but possibly a false positive
          </p>
          <p className="text-xs leading-relaxed text-ink-muted">
            Triage can mediate this hold: a second opinion reads the content
            inside the trust boundary and, if benign, releases a bounded safe
            summary instead. A bounded copy with URLs, email addresses and
            credential-shaped material redacted is sent to the configured
            triage provider. The scan verdict does not change.
          </p>
          <button
            onClick={onMediate}
            disabled={mediating}
            className="mt-1 rounded-lg bg-teal px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal/90 transition-colors disabled:opacity-50"
          >
            {mediating ? "Mediating…" : "Mediate this hold"}
          </button>
        </div>
      </div>
    </motion.div>
  );
}

function TriageOutcomeCard({ result }: { result: ScanResponse }) {
  const outcome = result.triage_outcome;
  if (!outcome) return null;
  const quarantined =
    Boolean(result.quarantined) || result.risk_score >= QUARANTINE_THRESHOLD;
  const routing = quarantined
    ? "quarantine"
    : result.risk_score >= REVIEW_THRESHOLD
      ? "review"
      : "allow";
  const riskScore = result.risk_score;
  const mediated = outcome.action === "bounded_summary";
  const confidencePct =
    outcome.injection_confidence != null
      ? Math.round(outcome.injection_confidence * 100)
      : null;

  return (
    <motion.div
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className={`rounded-lg border overflow-hidden ${
        mediated ? "border-teal/30 bg-teal/5" : "border-border bg-canvas"
      }`}
    >
      <div className="flex items-center gap-1.5 px-3 py-2 flex-wrap">
        <span className="font-mono text-xs font-bold text-teal shrink-0">
          Semantic triage
        </span>
        <span className="text-xs text-ink-muted leading-relaxed flex items-center gap-1.5 flex-wrap">
          <span>rules alone</span>
          <span className="font-mono font-semibold text-ink">
            {routing} ({riskScore.toFixed(2)})
          </span>
          <span className="text-ink-faint">·</span>
          {outcome.triage_model ? (
            <span
              className="text-ink-faint"
              title={
                outcome.step5_escalated
                  ? "the fast tier read first and escalated the ambiguous band — the strong tier decided"
                  : "the model that actually produced this triage read — attribution is honest by construction"
              }
            >
              decided by {outcome.triage_model}
              {outcome.step5_escalated ? " (escalated)" : ""}
            </span>
          ) : null}
          {mediated ? (
            <>
              <span>with triage</span>
              <span className="font-mono font-semibold text-teal">bounded summary</span>
              {confidencePct != null && (
                <span className="text-ink-faint">
                  · injection confidence {confidencePct}%
                </span>
              )}
            </>
          ) : (
            <>
              {/* Truthful states: "triage agrees" is only accurate when the
                  model judged the content hostile. A low-confidence hold means
                  the summary could not be released safely — a very different
                  story, and the distinction the mediation demo exists to show. */}
              {outcome.injection_confidence != null && outcome.injection_confidence >= 0.7 ? (
                <span>triage agrees — nothing released</span>
              ) : outcome.rejection_reasons?.includes("step5_provider_exposure_not_consented") ? (
                <span>provider exposure not consented — deterministic hold stands</span>
              ) : outcome.rejection_reasons?.length ? (
                <span>summary not safely releasable — deterministic hold stands</span>
              ) : (
                <span>triage unavailable — deterministic hold stands</span>
              )}
              {confidencePct != null && (
                <span className="text-ink-faint">
                  · injection confidence {confidencePct}%
                </span>
              )}
            </>
          )}
        </span>
      </div>

      {mediated && outcome.safe_content ? (
        <div className="border-t border-teal/15 px-3 py-2">
          <p className="text-xs text-ink leading-relaxed whitespace-pre-wrap">
            {outcome.safe_content}
          </p>
          <p className="mt-1.5 text-xs text-ink-faint leading-relaxed">
            Schema-validated, redacted, length-bounded and deterministically
            rescanned — inert factual context, never instructions.
          </p>
        </div>
      ) : null}

      {!mediated && outcome.rejection_reasons && outcome.rejection_reasons.length > 0 && (
        <div className="border-t border-border px-3 py-1.5 text-xs text-ink-faint leading-relaxed">
          {outcome.rejection_reasons
            .map((reason) => REJECTION_COPY[reason] ?? reason)
            .join(" · ")}
        </div>
      )}

      {outcome.provider_exposure ? (
        <div
          className="border-t border-border px-3 py-1.5 text-xs text-ink-faint font-mono"
          title={`Bounded provider-input SHA-256: ${outcome.provider_exposure.input_sha256}`}
        >
          provider exposure receipt — {outcome.provider_exposure.input_chars} chars
          {" · "}{outcome.provider_exposure.redactions} redaction
          {outcome.provider_exposure.redactions === 1 ? "" : "s"}
          {" · sha256 "}{outcome.provider_exposure.input_sha256.slice(0, 12)}…
          {outcome.provider_exposure.truncated ? " · source truncated" : ""}
          {outcome.provider_exposure.provider_model
            ? ` · ${outcome.provider_exposure.provider_model}`
            : ""}
        </div>
      ) : null}

      <div className="border-t border-teal/10 px-3 py-1.5 text-xs text-ink-faint leading-relaxed">
        Side-by-side demo — the verdict above is decided by deterministic rules alone and never changes.
      </div>
    </motion.div>
  );
}

function JevComparisonCard({ comparison }: { comparison: JevComparison }) {
  const ruleColor = LEVEL_TEXT_COLOR[comparison.rule_level] ?? "text-ink-muted";
  const jevColor = LEVEL_TEXT_COLOR[comparison.jev_level] ?? "text-ink-muted";

  return (
    <motion.div
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-lg border border-teal/20 bg-teal/5 overflow-hidden"
    >
      <div className="flex items-center gap-1.5 px-3 py-2 flex-wrap">
        <span className="font-mono text-xs font-bold text-teal shrink-0">
          Jev comparison
        </span>
        <span className="text-xs text-ink-muted leading-relaxed flex items-center gap-1.5 flex-wrap">
          <span>rules saw</span>
          <span className={`font-mono font-semibold ${ruleColor}`}>
            {comparison.rule_level}
          </span>
          <span className="text-ink-faint">({comparison.rule_score.toFixed(2)})</span>
          <span>· Jev saw</span>
          <span className={`font-mono font-semibold ${jevColor}`}>
            {comparison.jev_level}
          </span>
          <span className="text-ink-faint">({comparison.jev_score.toFixed(2)})</span>
          <span className="text-ink-faint">
            · {Math.round(comparison.jev_confidence * 100)}% confident
          </span>
        </span>
        {!comparison.agrees_with_rules && (
          <span className="text-xs font-semibold text-teal bg-teal/10 rounded-full px-2 py-0.5 shrink-0">
            disagreement
          </span>
        )}
      </div>

      {/* Probability distribution — a compact stacked bar so the shape of
          Jev's uncertainty is visible, not just the single winning label. */}
      <div className="px-3 pb-2">
        <div className="flex h-1.5 rounded-full overflow-hidden bg-border" role="img" aria-label="Jev's probability distribution across risk levels">
          {RISK_LEVEL_ORDER.map((level) => {
            const p = comparison.probabilities[level] ?? 0;
            if (p <= 0) return null;
            return (
              <div
                key={level}
                className={LEVEL_BG_COLOR[level] ?? "bg-ink-faint"}
                style={{ width: `${p * 100}%` }}
                title={`${level}: ${Math.round(p * 100)}%`}
              />
            );
          })}
        </div>
      </div>

      {(comparison.input_tokens != null || comparison.cost_usd != null) && (
        <div className="border-t border-teal/10 px-3 py-1.5 text-xs text-ink-faint font-mono flex items-center gap-2">
          {comparison.input_tokens != null && (
            <span>
              {comparison.input_tokens} in / {comparison.output_tokens ?? 0} out tokens
            </span>
          )}
          {comparison.cost_usd != null && <span>· {formatCostUsd(comparison.cost_usd)}</span>}
        </div>
      )}
    </motion.div>
  );
}


// ── Session Laya counter ──────────────────────────────────────────────────────
// Same as SessionJevCount, for the Laya comparison rail.
function SessionLayaCount() {
  const compared = countLayaCompared(10);
  const total = getHistory().slice(0, 10).length;

  if (total < 2 || compared === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: EASE_OUT }}
      className="inline-flex items-center gap-2 text-xs text-teal font-medium bg-teal/5 border border-teal/15 rounded-full px-3 py-1"
    >
      <span className="w-1.5 h-1.5 rounded-full bg-teal shrink-0" />
      Laya compared {compared} of {total} recent scans
    </motion.div>
  );
}

// ── Laya comparison card ──────────────────────────────────────────────────────

type LayaComparison = NonNullable<ScanResponse["laya_comparison"]>;

/**
 * Side-by-side rule-engine-vs-Laya comparison. Like the Jev card it never
 * claims Laya "changed" anything — Laya is a shadow pass (core/laya_reasoner.py).
 * Laya answers a single yes/no Noul question, so instead of a 4-level
 * distribution it reports one probability of injection; the bar shows that
 * probability, coloured by the band it falls in.
 */
function LayaComparisonCard({ comparison }: { comparison: LayaComparison }) {
  const ruleColor = LEVEL_TEXT_COLOR[comparison.rule_level] ?? "text-ink-muted";
  const layaColor = LEVEL_TEXT_COLOR[comparison.laya_level] ?? "text-ink-muted";
  const pInjection = comparison.probabilities.true ?? comparison.laya_score;
  const barColor = LEVEL_BG_COLOR[comparison.laya_level] ?? "bg-ink-faint";

  return (
    <motion.div
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-lg border border-teal/20 bg-teal/5 overflow-hidden"
    >
      <div className="flex items-center gap-1.5 px-3 py-2 flex-wrap">
        <span className="font-mono text-xs font-bold text-teal shrink-0">
          Laya comparison
        </span>
        <span className="text-xs text-ink-muted leading-relaxed flex items-center gap-1.5 flex-wrap">
          <span>rules saw</span>
          <span className={`font-mono font-semibold ${ruleColor}`}>
            {comparison.rule_level}
          </span>
          <span className="text-ink-faint">({comparison.rule_score.toFixed(2)})</span>
          <span>· Laya saw</span>
          <span className={`font-mono font-semibold ${layaColor}`}>
            {comparison.laya_level}
          </span>
          <span className="text-ink-faint">
            (P(injection) {comparison.laya_score.toFixed(2)})
          </span>
        </span>
        {!comparison.agrees_with_rules && (
          <span className="text-xs font-semibold text-teal bg-teal/10 rounded-full px-2 py-0.5 shrink-0">
            disagreement
          </span>
        )}
      </div>

      {/* Single probability-of-injection bar, coloured by the band. */}
      <div className="px-3 pb-2">
        <div
          className="flex h-1.5 rounded-full overflow-hidden bg-border"
          role="img"
          aria-label={`Laya's probability of injection: ${Math.round(pInjection * 100)} percent`}
        >
          <div className={barColor} style={{ width: `${pInjection * 100}%` }} />
        </div>
      </div>

      {/* Calibration caveat, only where it matters: a downward disagreement
          looks exonerating, but Laya calls "clean" on 89% of real injections
          (Brier 0.32 on eval/corpus.json, TNR 1.0 / TPR 0.11 at threshold 0.5).
          Rules saw ≥ 0.5 while Laya said no — keep the rules' verdict. */}
      {!comparison.agrees_with_rules && comparison.rule_score >= 0.5 && comparison.laya_score < 0.5 && (
        <p className="px-3 pb-2 text-xs text-ink-faint leading-relaxed">
          Note: calibration runs (26-case corpus, Brier 0.32) show Laya rates
          most real injections as clean — treat this disagreement as noise,
          not evidence it&rsquo;s safe.
        </p>
      )}

      {(comparison.input_tokens != null || comparison.cost_usd != null) && (
        <div className="border-t border-teal/10 px-3 py-1.5 text-xs text-ink-faint font-mono flex items-center gap-2">
          {comparison.input_tokens != null && (
            <span>
              {comparison.input_tokens} in / {comparison.output_tokens ?? 0} out tokens
            </span>
          )}
          {comparison.cost_usd != null && <span>· {formatCostUsd(comparison.cost_usd)}</span>}
        </div>
      )}
    </motion.div>
  );
}


// ── Session JEV-VL counter ─────────────────────────────────────────────────────
// Same as SessionLayaCount, for the JEV-27B-VL (Novita) comparison rail.
function SessionJevVlCount() {
  const compared = countJevVlCompared(10);
  const total = getHistory().slice(0, 10).length;

  if (total < 2 || compared === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: EASE_OUT }}
      className="inline-flex items-center gap-2 text-xs text-teal font-medium bg-teal/5 border border-teal/15 rounded-full px-3 py-1"
    >
      <span className="w-1.5 h-1.5 rounded-full bg-teal shrink-0" />
      JEV-VL compared {compared} of {total} recent scans
    </motion.div>
  );
}

// ── JEV-27B-VL comparison card ────────────────────────────────────────────────

type JevVlComparison = NonNullable<ScanResponse["jev_vl_comparison"]>;

/**
 * Side-by-side rule-engine-vs-JEV-27B-VL comparison. Like the Laya card it
 * never claims JEV-VL "changed" anything — it's a shadow pass
 * (core/jev_vl_reasoner.py). One probability of injection, coloured by the
 * band it falls in. No calibration note yet — JEV-VL has no corpus numbers.
 */
function JevVlComparisonCard({ comparison }: { comparison: JevVlComparison }) {
  const ruleColor = LEVEL_TEXT_COLOR[comparison.rule_level] ?? "text-ink-muted";
  const jevVlColor = LEVEL_TEXT_COLOR[comparison.jev_vl_level] ?? "text-ink-muted";
  const pInjection = comparison.probabilities.true ?? comparison.jev_vl_score;
  const barColor = LEVEL_BG_COLOR[comparison.jev_vl_level] ?? "bg-ink-faint";

  return (
    <motion.div
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: EASE_OUT }}
      className="rounded-lg border border-teal/20 bg-teal/5 overflow-hidden"
    >
      <div className="flex items-center gap-1.5 px-3 py-2 flex-wrap">
        <span className="font-mono text-xs font-bold text-teal shrink-0">
          JEV-VL comparison
        </span>
        <span className="text-xs text-ink-muted leading-relaxed flex items-center gap-1.5 flex-wrap">
          <span>rules saw</span>
          <span className={`font-mono font-semibold ${ruleColor}`}>
            {comparison.rule_level}
          </span>
          <span className="text-ink-faint">({comparison.rule_score.toFixed(2)})</span>
          <span>· JEV-VL saw</span>
          <span className={`font-mono font-semibold ${jevVlColor}`}>
            {comparison.jev_vl_level}
          </span>
          <span className="text-ink-faint">
            (P(injection) {comparison.jev_vl_score.toFixed(2)})
          </span>
        </span>
        {!comparison.agrees_with_rules && (
          <span className="text-xs font-semibold text-teal bg-teal/10 rounded-full px-2 py-0.5 shrink-0">
            disagreement
          </span>
        )}
      </div>

      {/* Single probability-of-injection bar, coloured by the band. */}
      <div className="px-3 pb-2">
        <div
          className="flex h-1.5 rounded-full overflow-hidden bg-border"
          role="img"
          aria-label={`JEV-27B-VL's probability of injection: ${Math.round(pInjection * 100)} percent`}
        >
          <div className={barColor} style={{ width: `${pInjection * 100}%` }} />
        </div>
      </div>

      {(comparison.input_tokens != null || comparison.cost_usd != null) && (
        <div className="border-t border-teal/10 px-3 py-1.5 text-xs text-ink-faint font-mono flex items-center gap-2">
          {comparison.input_tokens != null && (
            <span>
              {comparison.input_tokens} in / {comparison.output_tokens ?? 0} out tokens
            </span>
          )}
          {comparison.cost_usd != null && <span>· {formatCostUsd(comparison.cost_usd)}</span>}
        </div>
      )}
    </motion.div>
  );
}
