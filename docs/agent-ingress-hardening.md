# Hardening Elcaro for agent workflows

Status: proposed. Based on the local source and the offline DataBard outreach
walkthrough. These are improvements to Elcaro, not claims about production
behavior or detector accuracy.

## Before a hosted or write-capable pilot

1. **Make scan coverage explicit.** The gateway scans tool results and caller-
   marked text, but ordinary user turns are not scanned by default. Wrapping a
   retrieved excerpt in an unmarked user turn can leave it unscanned. Add a
   strict retrieval adapter: trusted connector code (not the fetched content)
   declares which items are external. Return a per-item outcome such as
   `scan_complete`, `review_required`, `not_scanned`, or `scan_error`. Missing
   provenance or missing coverage holds the item for review instead of looking
   clean. Preserve the distinction between genuine human input and retrieved text.
   See [`core/policy.py`](../core/policy.py) and
   [`core/usage.py`](../core/usage.py).
2. **Make strict policy non-overridable by callers.** The gateway accepts a
   request-level mode override, and `block` mode still forwards suspicious
   content with a warning. Offer a server-locked profile that does not permit
   weaker modes, holds flagged items, and stops on scan failure. Keep these
   guarantees separate from tool permissions: posting, shell commands, and
   signing still require independently checked authorization. See
   [`gateway/app.py`](../gateway/app.py) and [`core/policy.py`](../core/policy.py).
3. **Keep raw evidence out of the agent-facing result.** Middleware returns
   `original_content` and detailed indicators even when it quarantines;
   indicators can contain matched text and context. The gateway incident route
   does not check authorization in its handler and returns derived details
   including extracted paths and hosts. Provide a metadata-only result for agents;
   keep inspection of raw evidence behind an authenticated, tenant-scoped
   review path with explicit retention and expiry. Disable incident access for
   shared deployments unless that boundary is enforced. See
   [`app/middleware.py`](../app/middleware.py),
   [`core/schemas.py`](../core/schemas.py),
   [`gateway/app.py`](../gateway/app.py), and [`core/autopsy.py`](../core/autopsy.py).
   **PARTIAL 2026-12-28:** `core/agent_view.py` is the metadata-only projection
   (verdict, fixed-vocabulary technique names, coverage, safe_content — no
   indicators, explanations, or autopsy) and the MCP server's `scan_content`
   now returns it by default (`include_evidence=True` remains for auditors).
   Middleware `original_content`, gateway part-summary explanations, and the
   unauthenticated incident route are unchanged.

## After the boundary is in place

4. **Sign the policy outcome, not only the scan verdict.** The signed gateway
   payload commits to aggregate content hashes and risk, but not scan coverage,
   policy version, or per-item decisions. Version the signed schema and bind
   those fields and a caller-verifiable request identifier. Have consumers
   verify against a configured trusted key. A signature proves provenance of a
   verdict, not safety of the text or approval to act. See
   [`core/signing.py`](../core/signing.py) and [`gateway/app.py`](../gateway/app.py).
5. **Show containment before tuning detection.** Use an offline, synthetic,
   read-only workflow to demonstrate three outcomes: a benign item can reach
   drafting; a flagged or unscanned item stays in review; and neither can
   trigger a write without approval. Keep scan coverage, false positives, and
   action containment distinct when reporting results. The two excerpts in the
   initial DataBard walkthrough are a demo, not a benchmark.

Start with the local rules engine and a review queue; keep the hosted gateway,
secondary model calls, and action-capable tools out of the first pilot.

## Local showcase

From the Elcaro checkout, using the existing local virtual environment:

```sh
env -i PATH=/usr/bin:/bin .venv/bin/python -m examples.outreach_review
```

The example prints six synthetic outcomes as JSON Lines. `status` and `route`
describe the scan and whether the item can reach drafting. `proposed_action`
and `action_approval` describe an independent decision based on an action
selected by the operator or fixture, never by the retrieved text. For the same
clean content, local drafting needs no external approval, while a public
reply or paid measurement still requires approval. Flagged, unscanned and
failed scans stay in human review regardless of proposed action.

Only metadata is printed; the draft route is a label, not a generated reply.
Execution and publishing are disabled in every case. A future writer must
verify approval for the exact action independently. This is a routing demo,
not a detector benchmark or a production integration.

## Shipped since this document

- 2026-12-28 — `elcaro/safe_fetch.py` is the retrieval-boundary proof of
  concept for CLI/web sessions: fetch, text extraction, and scan happen
  inside the module and only `safe_content` plus the metadata-only view
  leave it; fetch/scan failures close with no content. Exposed as the
  `fetch_url` MCP tool and as `python -m elcaro.safe_fetch <url>`. SSRF
  guard covers scheme, credentials-in-URL, per-hop redirect revalidation,
  and private/loopback/reserved addresses.
- 2026-12-28 — **Elcaro Guard v1** ([Guard guide](guard.md)): `core/agent_view.py`
  gains strict routing — `action` is `allow` / `review` / `quarantine`, the
  0.3 flag band withholds content, quarantine notices are regenerated
  locally, and any non-complete coverage returns a fixed `held()` envelope
  (no remote free-form text). `local_engine()` builds a rules-only engine
  shared by all local paths. `safe_fetch` is hardened: requests pinned to a
  validated address per hop, SNI + Host from the logical host, userinfo/zone/malformed-URL rejection, encoded/partial/
  oversize-body refusal, and no URL/host/exception text in results. The
  `elcaro` CLI (`scan`/`fetch`/`status`/`history`) and opt-in `--record`
  JSONL history ship with it, plus `examples/devin-hooks.v1.json` (scoped
  PreToolUse blocker for `webfetch`) and `examples/guard-page.mjs`
  (ego-browser helper). The old truncate-and-scan-prefix behavior is gone —
  oversized input is held whole.
- 2026-12-28 — whitespace-fragmented base64 (a single-operator bypass of
  the contiguous-blob regex) is reassembled in `core/normalize.py`
  (`base64_defragment`); fragmentation evidence sits at the quarantine
  threshold because legitimate encoders do not chunk blobs into small
  whitespace-separated pieces.
