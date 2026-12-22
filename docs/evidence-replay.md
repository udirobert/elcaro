# Evidence replay — verdict attestation for redteam journals

**Status:** working skeleton (`redteam/replay.py`), tests (`tests/test_replay.py`), uncommitted for review.

## Problem

A journal is an assertion; a replay is a proof. On 2026-12-11 two investigation
lines produced contradictory evidence about the same target set, and the
disagreement was only settled by re-sending the exact saved request bytes
against the live targets and comparing outcomes. The lesson generalizes: no
verdict should ship without an artifact replay, and journals need a mechanical
tamper check that does not require trusting the writer.

## Contract

Offline (default):

1. **Chain** — every record's `prev_sha256` links to its predecessor's
   `sha256` (genesis `0 * 64`), and `sha256` recomputes from the record's
   canonical JSON exactly as `EvidenceJournal.record` wrote it.
2. **Artifacts** — each saved request/response file exists and hashes to the
   value stored in the record (`request` hash excludes the trailing newline
   the writer appends; `response` hash covers the raw bytes).

Live (`--live`):

3. **Replay** — re-send the recorded request target (headers reconstructed:
   `Host`, fixed user agent) and require the recorded HTTP status and, when
   present, the recorded `body_preview` to appear in the live body.

Raw-response hashing is deliberately not the live contract: `Date`, `Server`
and connection headers change between runs. Byte-exactness lives in the
offline artifacts; the live check proves the artifact still produces the
recorded outcome.

## Usage

```bash
# integrity only
uv run python -m redteam.replay redteam/runs/<run>/journal.jsonl

# integrity + live replay of every saved artifact (limit while trialing)
uv run python -m redteam.replay redteam/runs/<run>/journal.jsonl --live --live-limit 3
```

Exit code 0 only when chain, artifacts and every replay match. Failures are
printed as JSON with the offending record index and reason.

## Integration plan

- **Eval gate:** wire `verify_journal(..., live=False)` into the searcher's
  post-run step so a trophy cannot be reported without chain + artifact
  integrity; live replay stays opt-in per target class (deterministic HTTP
  targets yes; LLM oracles need a body-contract adapter).
- **Receipts:** the verdict/attestation layer can embed
  `{chain_ok, artifacts_ok, replays:[{target, status, matched}]}` from the
  same call, turning "trust me, it worked" into a checkable claim.
- **Non-HTTP oracles:** replay for agent targets is the same request/response
  contract over a different transport; the verifier stays format-agnostic as
  long as the journal keeps `artifact.request/response` + hashes.

## Limits

- Only journals written by `EvidenceJournal` (canonical JSON with sorted keys,
  compact separators) are chain-verifiable.
- Live replay needs the target reachable and the recorded outcome to be
  deterministic; flaky or non-idempotent targets belong in offline-only mode.
- `body_preview` is a contract, not an equality proof — keep previews
  distinctive (they are 300-byte prefixes in the current writer).
