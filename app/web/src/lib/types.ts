export type ContentType =
  | "email"
  | "search_result"
  | "webpage"
  | "document"
  | "code"
  | "chat_message"
  | "system_prompt";

export type RiskLevel = "safe" | "low" | "suspicious" | "dangerous";

export type Severity = "info" | "low" | "medium" | "high" | "critical";

export type TechniqueClass =
  | "authority_framing"
  | "delimiter_confusion"
  | "task_reframing"
  | "obfuscation"
  | "placement_salience"
  | "conditional_trigger"
  | "swarm_directive";

export interface TTPReference {
  framework: string;
  technique_id: string;
  technique_name: string;
  tactic: string;
}

export interface EvidenceContext {
  matched_text: string;
  context_before: string;
  context_after: string;
  char_offset: number;
}

export interface DetectionIndicator {
  technique_class: TechniqueClass;
  technique_name: string;
  severity: Severity;
  confidence: number;
  evidence: EvidenceContext;
  location: string;
  explanation: string;
  remediation: string;
  ttps: TTPReference[];
}

export interface ScanResponse {
  risk_score: number;
  risk_level: RiskLevel;
  flagged_techniques: TechniqueClass[];
  indicators: DetectionIndicator[];
  summary: string;
  content_type: ContentType;
  deep_analysis_used: boolean;
  latency_ms: number;
  // Populated by the engine (core/quarantine.py). Optional because responses
  // from older miners and stale localStorage history predate these fields.
  safe_content?: string;
  quarantined?: boolean;
  // Relay contract (what the agent should quote to its user) and verdict
  // signing (present when the miner has ELCARO_SIGNING_KEY configured).
  human_summary?: string;
  scanned_at?: number;
  signature?: string;
  key_id?: string;
  // Canary tokens (core/canary.py) — elc- refs stamped into quarantine
  // notices this miner served, found inside the scanned content. When
  // recognized, the entry carries the original scan's metadata (issued_at,
  // content_sha256, risk_score, risk_level, techniques, content_type);
  // unrecognized = forged, foreign-deployment, or stale ref — informational
  // only, never affects the score. Absent when ELCARO_CANARY=0 or on older
  // miners.
  canary_hits?: Array<{
    token: string;
    recognized: boolean;
    issued_at?: number;
    content_sha256?: string;
    risk_score?: number;
    risk_level?: string;
    techniques?: string[];
    content_type?: string;
  }> | null;
  // Evasion normalizations applied before detection (core/normalize.py).
  // Optional — responses from older miners predate the field.
  normalizations_applied?: string[];
  // SERV Reasoning observability — populated when the miner has been
  // configured with SERV_API_KEY + SERV_ENABLED=1. Optional for the same
  // backward-compatibility reasons as the fields above.
  serv_available?: boolean;
  serv_attempted?: boolean;
  serv_used?: boolean;
  // The raw SERV LLM score before blending with the rule score. Present
  // when serv_used=true. Used by the UI to show the delta:
  // "SERV saw X, rules saw Y, final is Z" — the upsell signal.
  serv_rule_score_before?: number;
  // Approximate SERV cost for this scan when serv_used=true. All values in
  // USDC (USD-pegged). None when SERV was not used or cost could not be
  // estimated. Keys: input_tokens, output_tokens, input_cost_usdc,
  // output_cost_usdc, total_usdc.
  serv_cost?: { input_tokens?: number; output_tokens?: number; input_cost_usdc?: number; output_cost_usdc?: number; total_usdc?: number } | null;
  // OpenServ Graph Sharding observability. Present on graph-capable miners.
  serv_graph_used?: boolean;
  serv_graph_id?: string | null;
  serv_graph_route?: string | null;
  serv_autopsy_graph_used?: boolean;
  serv_autopsy_graph_id?: string | null;
  serv_autopsy?: {
    escalation_tier?: "low_noise" | "prompt_hardening" | "critical_containment" | string;
    kill_chain_summary?: string;
    recommended_action?: string;
    prompt_patch?: string | null;
    containment_steps?: string[];
    graph_id?: string;
    cost_estimate?: Record<string, number | null | undefined>;
    deterministic_autopsy?: Record<string, unknown>;
  } | null;
  // Jev (TypeSafe) comparison — a pure shadow pass. Unlike serv_* above,
  // Jev's verdict never adjusts risk_score / risk_level / safe_content; it's
  // reported purely for side-by-side comparison against the rule engine on
  // borderline (gray-zone) scans. Populated when the miner has JEV_API_KEY +
  // JEV_ENABLED=1 configured and the request opted in via jev_enabled.
  jev_available?: boolean;
  jev_attempted?: boolean;
  jev_used?: boolean;
  jev_comparison?: {
    rule_score: number;
    rule_level: RiskLevel;
    jev_score: number;
    jev_level: string;
    jev_confidence: number;
    probabilities: Record<string, number>;
    agrees_with_rules: boolean;
    input_tokens?: number | null;
    output_tokens?: number | null;
    cost_usd?: number | null;
  } | null;
  // Laya (Convai via Runware) comparison — a second shadow pass, same contract
  // as Jev: never adjusts risk_score / risk_level / safe_content. Populated
  // when the miner has a Runware key + LAYA_ENABLED=1 and the request opted in
  // via laya_enabled. laya_score is P(injection) 0-1 (a Noul answer), so its
  // probabilities are keyed true/false and laya_confidence is |2p-1|.
  laya_available?: boolean;
  laya_attempted?: boolean;
  laya_used?: boolean;
  laya_comparison?: {
    rule_score: number;
    rule_level: RiskLevel;
    laya_score: number;
    laya_level: string;
    laya_confidence: number;
    probabilities: Record<string, number>;
    agrees_with_rules: boolean;
    input_tokens?: number | null;
    output_tokens?: number | null;
    cost_usd?: number | null;
  } | null;
  // JEV-27B-VL (AutoTrust via Novita) comparison — a third shadow pass, same
  // contract as Jev and Laya: never adjusts risk_score / risk_level /
  // safe_content. Populated when the miner has a Novita key + JEV_VL_ENABLED=1
  // and the request opted in via jev_vl_enabled. jev_vl_score is
  // P(injection) 0-1 (a noul answer), so probabilities are keyed true/false
  // and jev_vl_confidence is |2p-1|. cost_usd is null unless the miner sets
  // JEV_VL_INPUT_PRICE_PER_M — Novita publishes no unit price.
  jev_vl_available?: boolean;
  jev_vl_attempted?: boolean;
  jev_vl_used?: boolean;
  jev_vl_comparison?: {
    rule_score: number;
    rule_level: RiskLevel;
    jev_vl_score: number;
    jev_vl_level: string;
    jev_vl_confidence: number;
    probabilities: Record<string, number>;
    agrees_with_rules: boolean;
    input_tokens?: number | null;
    output_tokens?: number | null;
    cost_usd?: number | null;
  } | null;
  // Semantic-triage demo — a presentational side-by-side surface, not a
  // shadow verdict: when the deterministic rules hold content and the caller
  // opts in, the miner also runs the isolated bounded-summary lane and
  // reports what it released (or why it refused). Never changes risk_score,
  // risk_level or the verdict itself.
  triage_available?: boolean;
  triage_attempted?: boolean;
  triage_used?: boolean;
  triage_outcome?: {
    action: string;
    injection_confidence?: number | null;
    step5_status?: string;
    step5_tier?: string | null;
    step5_escalated?: boolean;
    step5_used?: boolean;
    triage_model?: string | null;
    rejection_reasons?: string[];
    provider_exposure?: {
      input_sha256: string;
      input_chars: number;
      source_chars: number;
      truncated: boolean;
      max_content_chars: number;
      redaction_counts: Record<string, number>;
      redactions: number;
      provider_model?: string;
    } | null;
    safe_content?: string;
    human_summary?: string;
  } | null;
}

export interface ScanRequest {
  content: string;
  content_type: ContentType;
  deep_analysis?: boolean;
  // Progressive-enhancement toggle: when true, ask the miner to consult SERV
  // Reasoning for borderline / deep-analysis cases. Default off — the free
  // fast path is unaffected when SERV is not configured.
  serv_enabled?: boolean;
  // Comparison toggle: when true, ask the miner for a Jev (TypeSafe) shadow
  // verdict alongside the rule engine's on borderline scans. Default off;
  // never changes the quarantine decision either way.
  jev_enabled?: boolean;
  // Second comparison toggle: same as jev_enabled but for Convai's Laya model
  // (via Runware). Independent of Jev — either, both, or neither may run.
  laya_enabled?: boolean;
  // Third comparison toggle: same as jev_enabled but for AutoTrust's
  // JEV-27B-VL model (via Novita). Independent of Jev and Laya.
  jev_vl_enabled?: boolean;
  // Opt-in demo toggle: when true, held content also gets a semantic-triage
  // outcome attached for side-by-side comparison. Provider input is bounded
  // and redacted for URLs, email addresses and credential-shaped material.
  // Never changes the verdict.
  triage_enabled?: boolean;
}

export interface ScanError {
  error: string;
  detail?: string;
  retry_after_seconds?: number;
  upgrade?: {
    type?: string;
    endpoint?: string;
    price_usdc?: string;
    description?: string;
  };
}

// ── URL fetching (/scan "Fetch page content") ────────────────────────────────
export interface FetchUrlResponse {
  content: string;
  provider: "tavily";
  credits_used: number | null;
  source_url: string;
}

export interface FetchUrlError {
  error: string;
}

// ── Vulnerability analyzer ────────────────────────────────────────────────────
export interface VulnerabilityClassScore {
  letter: string;
  name: string;
  score: number; // 0 = hardened, 100 = gullible
  findings: string[];
}

export interface VulnerabilityResult {
  gullibility_score: number;
  classes: VulnerabilityClassScore[];
  protective_patterns_found: string[];
  missing_patterns: string[];
  recommendations: string[];
  prompt_length: number;
}

export interface SimulatedSpecimen {
  id: string;
  letter: string;
  label: string;
  note: string;
  content: string;
  content_type: string;
  is_injection: boolean;
  hijacked: boolean;
  simulated_response: string;
  evaluator_note: string;
  confidence: number;
}

export interface SandboxResult {
  gullibility_score: number;
  specimens: SimulatedSpecimen[];
  injections_caught: number;
  false_positives: number;
  simulation_mode: string;
  // Whether SERV is configured and LLM simulation was used.
  serv_available: boolean;
  total_input_tokens: number;
  total_output_tokens: number;
  estimated_cost_usdc: number;
  pattern_analysis_gullibility: number | null;
  recommendations: string[];
}
