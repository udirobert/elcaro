# Hardening Elcaro for agent workflows

**Status: local Guard v1 released; hosted enforcement remains partial.**
See the [release checks](guard.md#guard-v1-release-status) for what was
verified. The gaps below concern paths that can still deliver unscanned
content or authorize actions independently of Guard.

## Pilot checklist

- [x] Hold suspicious, incomplete and failed local scans instead of passing
  a scanned prefix or raw evidence to the agent.
- [x] Provide read-only email intake and a local dashboard for opt-in
  decisions. A completed scan can still end in quarantine.
- [x] Establish an [offline Guard routing baseline](guard-calibration.md)
  for false quarantines, review interruptions and missed injections.
- [ ] Confirm hook loading in a fresh session and inventory unguarded
  retrieval paths. A dashboard of recorded events cannot measure bypasses.
- [ ] Verify the Gmail workflow with a consenting operator and test mailbox.
- [ ] Run the [Phase 2 held-out evaluation](../lexsi-eval/PLAN-phase2.md)
  before changing gateway defaults. Measure task completion as well as
  compromise rates and unnecessary holds.

## Next decisions

See the [external validation roadmap](guard-validation.md) for deadlines,
reviewer responsibilities and the distinction between a demo and independent
evidence.

- **Local Guard:** keep the [baseline](guard-calibration.md#results)
  fixed. Follow the frozen [operating-point protocol](guard-precision-v2.md)
  and seal the independent sample before further detector tuning. The
  [development targets](guard-calibration.md#development-targets) are not
  a reason to lower thresholds or exempt a source.
- **Gateway:** keep the [draft Phase 2 study](../lexsi-eval/PREREG-phase2.md)
  separate. Its design holds the detector fixed to compare policy changes.
  Pin the study revision before detector work diverges. Do not use its
  held-out tasks to tune local rules.
- **Frontend:** automate the [manual release check](../deploy/README.md#verify-the-published-reference)
  independently of detector work. Run it after production publication,
  not on untrusted pull requests. Bound the wait for the intended SHA;
  report failures, timeouts, superseded deploys and verified no-change
  skips separately. Never log returned page text.
  Automation is proposed, not installed.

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
   (verdict, fixed-vocabulary technique names, fixed-shape finding metadata,
   coverage, safe_content — no indicator evidence, explanations, or autopsy)
   and the MCP server's `scan_content` now returns it by default
   (`include_evidence=True` remains for auditors).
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

## Implementation references

- **Strict local routing and pinned retrieval** — [`core/agent_view.py`](../core/agent_view.py)
  (`local_engine`, `scan_text`, `held`, `agent_scan_view`) and
  [`elcaro/safe_fetch.py`](../elcaro/safe_fetch.py): per-hop validated IP
  pinning, userinfo/zone/malformed-URL rejection, encoded/partial/oversize
  refusal, and no URL/host/exception text in results.
- **Optional local surfaces** — [`elcaro/gmail.py`](../elcaro/gmail.py)
  (read-only first-listed-message intake),
  [`examples/guard-page.mjs`](../examples/guard-page.mjs) (`guardPage` /
  `guardGmail` ego-browser helpers) and
  [`elcaro/dashboard.py`](../elcaro/dashboard.py) (private static HTML
  snapshot of opt-in history).
- **Normalization** — [`core/normalize.py`](../core/normalize.py)
  (`base64_defragment`): reassembles base64 split by whitespace before
  detection. Fragmentation alone scores 0.5, the quarantine threshold.
  This can also hold benign encoded data, so the rule still needs
  validation on held-out examples.
