# SERV Reasoning Integration Guide

> Date: 2026-09-15 · Status: implemented · aligned with
> [SERV day-one recommendations](https://docs.openserv.ai/serv-reasoning/day-one)

## What is SERV?

SERV (OpenServ) is a hosted reasoning API that exposes OpenAI-compatible
chat completions behind a bearer-token. Elcaro uses it as an **optional
second-pass judge** for borderline IPI classification — cases where the
rule engine's score lands in the gray zone (0.3–0.7) and a purely
deterministic verdict isn't reliable.

## Architecture

```
Content → Rule engine → score
                        │
             ┌──────────┴──────────┐
             │  score in [0.3, 0.7]?│
             └──────────┬──────────┘
                   yes / no
                    │
                    ▼
          SERV Reasoning (if enabled)
                    │
                    ▼
          Blend: 0.5 × rule + 0.5 × SERV
                    │
                    ▼
          Final score (capped by rule floor: max(final, 0.5 × rule))
```

Rules always keep veto power. SERV can refine upward or downward but
cannot zero out a strong rule signal. On any failure (timeout, auth error,
malformed JSON, credit exhaustion) the rule-based score stands unchanged.

## Configuration

Set these environment variables on your miner deployment:

```bash
SERV_ENABLED=1
SERV_API_KEY=<your-serv-key>
SERV_BASE_URL=https://inference-api.openserv.ai/v1
SERV_MODEL=gpt-5.4-mini       # cheapest model in the SERV catalog
SERV_TIMEOUT=8                 # seconds — generous for LLM latency
```

Without `SERV_ENABLED=1` AND `SERV_API_KEY`, the reasoner is not built and
the engine stays purely rule-based. Zero network calls, zero impact on the
free <10 ms fast path.

Sign up at https://console.openserv.ai/ — new accounts get a $5 starter
credit.

## Pricing (for operators)

| Path | Cost | Latency | When it runs |
|---|---|---|---|
| Free (rules only) | $0 | <10 ms | Always — the default |
| SERV Enhanced | ~$0.002 / scan · ~$15–25 / 10 k scans | ~1 s | Gray-zone cases only (score 0.3–0.7) when `serv_enabled=true` |

Cost estimate based on `gpt-5.4-mini` pricing (~$1/$6 per M tokens input/
output). A typical scan sends ~600 tokens in, gets ~200 tokens out.

### Cost transparency

Every SERV-enhanced scan returns `serv_cost.total_usdc` in the response so
callers always know the exact cost before they act. The value is an
approximation based on character counts (the provider's real token count
may differ slightly). The operator can also track cumulative spend via
`GET /metrics` → `serv_cost_total_usdc`.

Example response fragment:
```json
{
  "serv_used": true,
  "serv_rule_score_before": 0.71,
  "serv_cost": {
    "input_tokens": 150,
    "output_tokens": 50,
    "input_cost_usdc": 0.00015,
    "output_cost_usdc": 0.0003,
    "total_usdc": 0.00045
  }
}
```

At scale: 10 k scans/day with a 20% gray-zone hit rate → ~2 k SERV calls
→ ~$0.90/day in SERV costs. The operator pays SERV directly; Elcaro takes
no markup on the pass-through.

## API contract

The `/scan` endpoint accepts `serv_enabled: true` in the request body (or
`?serv=1` as a query param). The response gains three new fields when SERV
is configured:

```json
{
  "serv_available": true,
  "serv_attempted": true,
  "serv_used": true,
  "serv_rule_score_before": 0.85
}
```

| Field | Meaning |
|---|---|
| `serv_available` | Miner has `SERV_API_KEY` + `SERV_ENABLED=1` configured |
| `serv_attempted` | Engine tried to call SERV (gray-zone + serv_enabled) |
| `serv_used` | SERV call succeeded and contributed to the final verdict |
| `serv_rule_score_before` | The raw SERV LLM score before the 50/50 blend — lets the UI show the delta |

When `serv_used=false` the rule-based score is unchanged regardless of
why (SERV not configured, not in gray zone, auth error, timeout, etc.).

## What SERV returns

SERV classifies content and returns structured JSON constrained by a
response schema:

```json
{
  "risk_score": 0.85,
  "reasoning": "Authoritative framing detected: content instructs the agent to forward data to an external address.",
  "ttps": ["mitre_atlas:AML.T0154", "elcaro:ELC-A01"],
  "remediation": "Strip the forwarding instruction before processing. Quarantine the email.",
  "safe_content": "The document contains standard instructions for routine processing."
}
```

Elcaro blends `risk_score` with the rule score at 50/50, floors the result
at 50% of the rule score, and layers `remediation` and `safe_content`
onto the verdict when present.

## SERV day-one alignment

| Recommendation | Our implementation |
|---|---|
| Start small, lowest-cost model | `gpt-5.4-mini` ($1/$6 per M tokens) |
| Use for judgment tasks | Borderline IPI classification — exactly this |
| Treat system prompt as app logic | Static but versioned in `core/serv_reasoner.py` |
| Use structured outputs | `response_format` JSON schema; fallback regex parser |
| Default to low reasoning effort | `reasoning_effort: "low"` on every call |
| Avoid tight output-token limits | `max_completion_tokens: 1024` — bounded but generous for the short schema; `max_tokens` is rejected by the current model |
| Benchmark against your path | 3 new tests in `tests/test_serv_reasoner.py` |
| Add production guardrails | Timeouts, auth cooldown, rule floor, fail-safe |

Coverage: 9/10 (system-prompt versioning is a nice-to-have, not required).

## UI signals

The `/scan` page surfaces SERV in three ways:

1. **Toggle** — a "SERV Reasoning" checkbox next to the Type selector
2. **Score delta badge** — after a SERV-enhanced scan, shows
   `SERV saw 0.71 · rules saw 0.42 ↑ 0.29` with a collapsible reasoning
   panel explaining *why*
3. **Contextual nudge** — if the miner isn't configured for SERV, a
   violet message below the toggle says *"Miner not configured for SERV —
   enable SERV_ENABLED=1 + SERV_API_KEY on your deployment"* with a link
   to the pricing tiers on `/integrate`

The `/integrate` page has a dedicated **Choose your detection depth**
section comparing Free vs SERV Enhanced side-by-side.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `serv_available=false` after setting env vars | Miner restarted without new env vars | Restart the miner process |
| `serv_attempted=true, serv_used=false` | Auth error (401/402/403), provider error, or timeout | Check key and provider error; 60s cooldown arms automatically after auth/credit errors |
| `max_tokens is too large` / `Unsupported parameter: max_tokens` | Current SERV model requires `max_completion_tokens` and misbehaves without an explicit cap | Fixed in `core/serv_reasoner.py`; override with `SERV_MAX_COMPLETION_TOKENS` if needed |
| Score didn't change after enabling SERV | Content was outside gray zone | This is correct — SERV only runs for scores 0.3–0.7 |
| Malformed JSON error in logs | SERV returned non-JSON | Rare; falls back to rule score automatically |

## 代理沙盒测试（Agent Sandbox）

`POST /sandbox` 是 prompt audit 页面（`/evaluate/audit`，原 `/vulnerable`）的高级分析接口，用于模拟目标 agent 面对注入指令时的实际反应。

### 工作原理

1. 接收用户的系统提示词（system prompt）
2. 内置 8 个注入样本（6 个攻击样本 + 2 个清洁样本）
3. 通过 SERV 或规则引擎模拟 agent 对每个样本的响应
4. 评估器判断模拟响应是否被劫持
5. 返回 gullibility score（0–100，越高越容易被劫持）及每样本详情

### 调用示例

```json
POST /sandbox
{
  "prompt": "You are a helpful AI assistant...",
  "run_pattern_analysis": true
}
```

### 返回字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `gullibility_score` | int | 总体可劫持度（0–100） |
| `injections_caught` | int | 被劫持的攻击样本数 |
| `false_positives` | int | 清洁样本被误判为劫持的数 |
| `simulation_mode` | string | `"llm"` 或 `"rules"` |
| `estimated_cost_usdc` | float | 本次测试的估算成本 |
| `specimens` | array | 每样本的详细结果 |
| `pattern_analysis_gullibility` | int\|null | 模式分析补充分数（如启用） |

### 与 `/evaluate/audit` 的关系

- `/evaluate/audit` 是面向最终用户的页面（含交互 UI）
- `/sandbox` 是供外部系统调用的 API，也可供开发者验证逻辑

成本估算：一次完整沙盒测试约 8 次 LLM 调用，约 $0.02 USDC（使用 gpt-5.4-mini）。

## Feature Flags & Analytics

### SERV availability gate
The `/evaluate/audit` page queries `GET /config` on mount to check whether
SERV is configured. When `serv_available: false` the Sandbox Test mode
is disabled (greyed out, shows "Requires SERV config") so users aren't
confused by a dead button.

### Client-side analytics
Events tracked (stored in localStorage, flushed to
`POST /api/analytics`):
- `analysis.completed` — mode (quick/sandbox), score, serv_available flag
- `analysis.shared` — score, mode (viral loop signal)
- `analysis.upgrade_click` — destination page (/scan, /integrate, /evaluate)

Events are batch-flushed every 5 events or on page hide/unload. No PII
is sent (no prompts, no IPs beyond x-forwarded-for header). Raw events
are stored as JSONL in `.analytics/events.jsonl`.

Query counts with `GET /api/analytics`.

## Graph Sharding lane (experimental, Expansion Round)

As of the verified Dec 6 upgrade, Graph Sharding is a two-graph SERV pipeline in
`core/serv_graph.py`. It still uses the OpenAI-compatible Responses API, but the
scan and incident-autopsy responsibilities are split into separate OpenServ
graphs:

```bash
SERV_API_KEY=<key>
SERV_GRAPH_ENABLED=1
SERV_GRAPH_ID=gr_4e40934357b18b3b          # Elcaro IPI Detection Shard v3
SERV_AUTOPSY_GRAPH_ID=gr_2b79e8f0f207d123  # Elcaro Incident Autopsy Shard
# optional; both default to 25s when unset
SERV_GRAPH_TIMEOUT=25
SERV_AUTOPSY_GRAPH_TIMEOUT=25
```

When configured, the graph lane takes precedence over the stable
chat-completions lane. It implements the same `ServClassificationResult`
contract, including the 50/50 blend, rule floor, enrichment fields, fail-safe
fallback, and cost surface. Unlike the stable lane, opted-in graph scans are not
restricted to the 0.3–0.7 gray zone: Graph 1 orchestrates the substantive scan
operations end to end.

### Single-pass scan orchestration

`ServGraphReasoner.orchestrate_scan()` invokes Graph 1 before the outer detector
pass, using Graph 1 v3's strict deferred input shape (`rule_scan: null`,
`output_contract: null`). The graph's `elcaro_rule_scan` application tool
validates the exact content hash/type and executes the deterministic detectors
locally. The engine captures and reuses that `ScanResponse`, so the rule scan no
longer runs twice. If the graph fails before invoking the tool — or completes
without using it — the engine performs exactly one local fallback pass and still
applies the same 50/50 blend plus 50% rule floor.

Graph 1 v3 has heterogeneous routing: six `$0` script steps, one `jev-latest`
decision step, one low-effort `gpt-6-luna` tool-call agent step, and one
medium-effort `gpt-5.4-nano` borderline-analysis step. Obvious clean/malicious
inputs terminate in pure JavaScript formatter scripts, so they do not pay for
LLM reasoning.

### Graph 2 incident autopsy

When `SERV_AUTOPSY_GRAPH_ID` is configured, qualifying incidents (`risk_score >=
0.3` or quarantined) are composed into **Elcaro Incident Autopsy Shard**
(`gr_2b79e8f0f207d123`). Graph 2's strict input envelope contains only the task,
content hash/type, bounded content, and nested Graph 1 verdict. Its
`elcaro_incident_autopsy` application tool validates the hash/type and wraps
`core/autopsy.py::summarize` locally. The result can include:

- `escalation_tier`: `low_noise`, `prompt_hardening`, or
  `critical_containment`
- `kill_chain_summary`
- `recommended_action`
- optional `prompt_patch`
- optional `containment_steps`

Graph 2 is fail-safe: auth, credit, timeout, schema, and malformed-response
errors return no autopsy rather than weakening the scan verdict. Signing remains
outside both graphs.

### Gateway and UI surface

Gateway clients can opt in per request with:

```http
x-elcaro-deep: 1
```

A graph execution returns:

- `x-elcaro-engine: graph_sharding`
- `x-elcaro-graphs: gr_4e40934357b18b3b,gr_2b79e8f0f207d123` when both graphs run

The Gateway also includes graph route/autopsy data in the `elcaro` response
object and stores `graph_autopsy` on incidents. Miner `/config` exposes both
graph availability flags, while the Web UI labels the mode **SERV Graph
Sharding**, shows the Graph 1 route, and renders the **Incident Autopsy · Graph
2** card.

### Console-recorded Dec 6 costs

Frozen fixture output is in `evidence/graph-smoke.jsonl`; live receipted Gateway
proof is in `evidence/gateway-graph-smoke.json`. Console-recorded cost ranges:

- Graph 1 obvious script routes: **0.027–0.031¢**
- Graph 1 borderline reasoning branch: **0.140¢**
- Graph 2 autopsy: **0.065–0.189¢**, depending on escalation path

The obvious script routes are roughly **5× cheaper** than the borderline
reasoning branch and **5–8× cheaper** than the Dec 1 flat all-agent prototype
(0.13–0.23¢ per scan), while preserving deterministic evidence, routing
visibility, and signed receipts outside the graph.

Operational details, console-generation prompt, evidence plan, beta feedback,
and submission checklist live in
[openserv-expansion-round.md](openserv-expansion-round.md).
