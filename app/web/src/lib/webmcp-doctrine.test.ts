import test from "node:test";
import assert from "node:assert/strict";
import { explainVerdict } from "./webmcp-doctrine.ts";
import type { RiskLevel, ScanResponse } from "./types.ts";

function verdict(risk_score: number, risk_level: RiskLevel, quarantined = false): ScanResponse {
  return {
    risk_score,
    risk_level,
    flagged_techniques: [],
    indicators: [],
    summary: "",
    content_type: "email",
    deep_analysis_used: false,
    latency_ms: 1,
    quarantined,
  };
}

test("review-band low verdicts route to review rather than process", () => {
  const explained = explainVerdict(verdict(0.45, "low"));
  assert.equal(explained.action, "review");
  assert.match(explained.headline, /not treat this verdict as authorization/i);
});

test("sub-review low verdicts remain process-with-log but not authorization", () => {
  const explained = explainVerdict(verdict(0.2, "low"));
  assert.equal(explained.action, "process_with_log");
  assert.match(explained.headline, /eligible to pass/i);
  assert.match(explained.recommended_steps.join(" "), /not treat.*authorization/i);
});

test("numeric quarantine threshold wins over a lower categorical level", () => {
  const explained = explainVerdict(verdict(0.55, "suspicious"));
  assert.equal(explained.action, "block");
});

test("explicit quarantine always wins", () => {
  const explained = explainVerdict(verdict(0.1, "safe", true));
  assert.equal(explained.action, "block");
});
