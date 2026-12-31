"use client";

import { motion, useMotionValue, useTransform, animate } from "framer-motion";
import { useEffect, useState } from "react";
import type { RiskLevel } from "@/lib/types";

interface RiskMeterProps {
  score: number;
  level: RiskLevel;
  latencyMs: number;
  // When present, animate from this starting score to the final score —
  // used by the SERV score-blend animation so users see the rules' score
  // move toward the blended result.
  ruleScoreBefore?: number | null;
}

const LEVEL_COLORS: Record<RiskLevel, string> = {
  safe: "#1A8A7A",
  low: "#2563EB",
  suspicious: "#D4860A",
  dangerous: "#E5533D",
};

const LEVEL_BG: Record<RiskLevel, string> = {
  safe: "bg-safe-bg",
  low: "bg-low-bg",
  suspicious: "bg-suspicious-bg",
  dangerous: "bg-dangerous-bg",
};

// What the score means for the caller, folded into the same badge as the
// level itself. Risk level is a coarse display bucket; routing doctrine is
// numeric (0.5 quarantine, 0.3 review), so the action must derive from the
// score rather than the bucket. Otherwise score 0.45 can read simultaneously
// as "low / likely safe" and "review".
function actionForScore(score: number): string {
  if (score >= 0.5) return "quarantine";
  if (score >= 0.3) return "review";
  return "allow eligible";
}

export function RiskMeter({ score, level, latencyMs, ruleScoreBefore }: RiskMeterProps) {
  const motionScore = useMotionValue(0);
  const displayScore = useTransform(motionScore, (v) => v.toFixed(2));
  const [showLatency, setShowLatency] = useState(false);

  useEffect(() => {
    // If a rule score was provided, animate from there to the final score
    // so the user sees SERV move the needle.
    const start = ruleScoreBefore !== null && ruleScoreBefore !== undefined
      ? ruleScoreBefore
      : 0;
    const controls = animate(motionScore, score, {
      duration: score !== start ? 0.9 : 0.7,
      ease: [0.16, 1, 0.3, 1],
    });

    // Stagger the latency reveal
    const timeout = setTimeout(() => setShowLatency(true), 600);
    return () => {
      controls.stop();
      clearTimeout(timeout);
    };
  }, [score, motionScore, ruleScoreBefore]);

  const color = LEVEL_COLORS[level];

  return (
    <motion.div
      className="flex items-baseline gap-3 flex-wrap"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
    >
      {/* Score — the hero number */}
      <motion.span
        className="text-4xl sm:text-5xl font-black tracking-tight"
        style={{ color }}
        initial={{ scale: 0.7, opacity: 0, filter: "blur(8px)" }}
        animate={{ scale: 1, opacity: 1, filter: "blur(0px)" }}
        transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
      >
        <motion.span>{displayScore}</motion.span>
      </motion.span>

      {/* Level + verdict — one badge, not two. The safe case gets a quiet
          scale-in "clean" moment: scanning your own content is often an
          anxious act, and the good outcome deserves a beat of recognition. */}
      <motion.span
        className={`text-xs font-bold px-2.5 py-1 rounded-md ${LEVEL_BG[level]}`}
        style={{ color }}
        initial={
          level === "safe"
            ? { opacity: 0, scale: 1.6 }
            : { opacity: 0, x: -8 }
        }
        animate={
          level === "safe"
            ? { opacity: 1, scale: 1 }
            : { opacity: 1, x: 0 }
        }
        transition={{
          delay: 0.25,
          duration: level === "safe" ? 0.45 : 0.3,
          ease: [0.16, 1, 0.3, 1],
        }}
      >
        <span className="uppercase tracking-widest">{level}</span>
        <span className="opacity-60 font-medium"> · {actionForScore(score)}</span>
      </motion.span>

      {/* Bar */}
      <div className="flex-1 min-w-16 max-w-40 h-1 rounded-full bg-border overflow-hidden self-center">
        <motion.div
          className="h-full rounded-full"
          style={{ backgroundColor: color }}
          initial={{ width: "0%" }}
          animate={{ width: `${Math.min(score * 100, 100)}%` }}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1], delay: 0.1 }}
        />
      </div>

      {/* Latency — fades in after the score lands */}
      <motion.span
        className="text-xs text-ink-faint font-mono self-center"
        initial={{ opacity: 0 }}
        animate={{ opacity: showLatency ? 1 : 0 }}
        transition={{ duration: 0.3 }}
      >
        {latencyMs > 0 ? `${latencyMs}ms` : "<1ms"}
      </motion.span>
    </motion.div>
  );
}
