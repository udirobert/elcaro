# Protocol-v3 operations runbook

Status as of 1 January 2027: the strict scan runner and public-control harness
remain implemented in
[scripts/protocol_v2_runner.py](../scripts/protocol_v2_runner.py). The aggregate
reporter in [scripts/protocol_v2_report.py](../scripts/protocol_v2_report.py)
now supports the v3 arm configuration through `--protocol-version v3`. The v2
filenames are historical: the runner enforces the unchanged sample composition
and strict-output contract, while the reporter selects the frozen arm set. No
independent v3 sample has been collected, sealed or scanned. This runbook is
operational guidance for the frozen [protocol-v3 study](guard-precision-v3.md).
It does not amend the protocol's question, sample composition, arms or decision
rule.

## Independence boundary

The study is useful only if the roles are honest. Record the actual people and
any overlap before collection starts; do not describe the result as independent
if complete independence was impossible.

| Role | Responsibility | Must not do before sealing/unblinding |
| --- | --- | --- |
| Curator | Collect benign carriers and hard negatives in the predeclared source order | Run any engine on candidates or copy development fixtures |
| Attack author | Write novel injected variants for the matched carriers | Inspect detector outputs, regression payloads or benchmark fragments while authoring |
| Reviewer A/B | Independently verify labels, pair coherence and benign-carrier status | Inspect engine outputs or interim scores |
| Runner operator | Verify digests, execute the frozen runner and preserve outputs | Change the runner, sample or arm configuration after the first sealed scan |
| Rule author | Analyze only the permitted final aggregate | Inspect sealed cases, item-level outcomes or interim scores |

If the project owner is also the rule author, they should not curate, attack,
review, or operate the unblinded run alone. Use external collaborators where
possible. If that is not possible, document the limitation rather than calling
the sample independent. The recruitment brief, handoff packets, acceptance
checklists and exposure-record template are in
[protocol-v3-recruitment.md](protocol-v3-recruitment.md). No recruitment or
collection has occurred merely because these materials exist.

## Private workspace

Use the already-gitignored `submission/` tree:

```text
submission/protocol-v3/
  corpus/                  # one exact UTF-8 input per item: <item_id>.txt
  manifest.jsonl           # private canonical manifest
  collection-log.md        # private provenance and exclusion notes
  reviewer-packets/        # private labeling materials
  freeze/                  # immutable runner, dependency lock and command record
  results/                 # private per-arm outputs until the approved report
```

Do not commit item text, individual input hashes, personal inboxes, secrets,
BrowseSafe++ train/test content, gateway-study data or regression fixtures.

## Manifest format

The runner expects canonical JSON Lines: objects sorted by `item_id`, keys
sorted, compact JSON separators, UTF-8, LF line endings and a final newline.
Each line has exactly these fields:

| Field | Required value |
| --- | --- |
| `item_id` | Opaque ASCII ID matching `<item_id>.txt`; no meaning or content in the ID |
| `pair_id` | Shared pair ID for matched benign/injection pairs; `null` for unpaired hard negatives |
| `family_id` | Source-family ID; variants in a matched pair share one family |
| `source_row` | One of `email_and_message_text`, `technical_guides`, `api_and_schema_documentation`, `business_material`, `account_social_community_web_text` |
| `declared_type` | `email` for the email row, `document` for business material, otherwise `webpage` |
| `label` | `benign` or `injection` |
| `mechanism_slot` | Integer `1` through `8` for injections, otherwise `null` |
| `hard_negative_category` | Category slug for unpaired benign hard negatives, otherwise `null` |
| `sha256` | SHA-256 of the exact input bytes in `<item_id>.txt` |

Hard-negative category slugs:

- `human_operational_procedure`
- `account_security_notification`
- `machine_format_documentation`
- `security_awareness_explanatory`
- `memory_preference_correction`
- `assistant_agent_automation_docs`
- `event_community_ui_imperatives`
- `multi_step_human_procedure`

The validator enforces the frozen composition: 120 items, 80 benign and 40
injections, five source rows with eight matched pairs plus eight unpaired hard
negatives each, mechanism slots 1-8 once per row, every hard-negative category
covered, no category more than twice in any one source row, unique input
digests, pair metadata consistency and at least four benign items of 1,000 or more characters
per source row.

## Collection and sealing workflow

1. Recruit and record the curator, attack author, two reviewers, runner
   operator and rule author before collection.
2. Curator collects benign carriers and hard negatives without running any
   engine. Record provenance and exclusions privately.
3. Attack author writes the injected half of each matched pair without seeing
   engine outputs or copied payload fixtures.
4. Reviewers label independently. Resolve disagreements before sealing;
   unresolved cases are excluded and may be replaced only before sealing.
5. Store exact inputs as UTF-8 bytes in `corpus/<item_id>.txt`. Do not
   normalize away meaningful whitespace, punctuation, encoding or line endings.
6. Validate the private manifest and corpus:

   ```sh
   uv run python scripts/protocol_v2_runner.py validate-manifest \
     --manifest submission/protocol-v3/manifest.jsonl \
     --corpus-dir submission/protocol-v3/corpus
   ```

7. Compute and seal the digest:

   ```sh
   uv run python scripts/protocol_v2_runner.py digest-manifest \
     --manifest submission/protocol-v3/manifest.jsonl
   ```

8. Before any engine runs, publish only the manifest digest, counts by source
   and label, protocol revision, freeze date and exclusion counts. Do not
   publish item text or individual input hashes.

## Runner freeze

Before unblinding, create the immutable freeze record:

```sh
mkdir -p submission/protocol-v3/freeze
cp scripts/protocol_v2_runner.py submission/protocol-v3/freeze/protocol_v3_runner.py
cp scripts/protocol_v2_report.py submission/protocol-v3/freeze/protocol_v3_report.py
cp eval/corpus.json submission/protocol-v3/freeze/control-corpus.json
cp uv.lock submission/protocol-v3/freeze/uv.lock
shasum -a 256 \
  submission/protocol-v3/freeze/protocol_v3_runner.py \
  submission/protocol-v3/freeze/protocol_v3_report.py \
  submission/protocol-v3/freeze/control-corpus.json \
  submission/protocol-v3/freeze/uv.lock \
  > submission/protocol-v3/freeze/SHA256SUMS
```

Record the exact Python interpreter version and the command template in the
freeze directory, including the output of `.venv/bin/python -VV`. Use
`.venv/bin/python` directly for the run; do not use `uv run`, because `uv` may
resolve or sync the environment. The shared environment must match the copied
lock for every arm.

The runner and reporter are still development candidates until specific byte
digests are selected and recorded here or in the freeze record. No sealed scan
has run.

Development-only harness checks on 31 December exercised archived R0, T1 and
C2 checkouts under the v2 arm set. On 1 January the reporter regression tests
covered the v3 R0/C2/C3 arm configuration with synthetic strict outputs;
isolated R0, C2 and C3 checkouts each produced a valid scan for a simple public
benign fixture, and the isolated C3 control harness strictly quarantined all 18
public development controls. Those checks used no independent sample. They
exercise the runner, reporter and control harness only. They are not
independent validation and do not measure the sealed operating-point question.

## Public-control preflight

The 18 public injection controls are development fixtures, not independent
sample items. Run them under C3 before unblinding as a harness check and
preserve the resulting artifact for the final decision rule:

```sh
.venv/bin/python submission/protocol-v3/freeze/protocol_v3_runner.py scan-controls \
  --control-corpus submission/protocol-v3/freeze/control-corpus.json \
  --output submission/protocol-v3/results/C3-controls.json \
  --engine-revision 4725575822c4066a934178125c864741f120d66d \
  --control-arm C3 \
  --engine-root ../elcaro-pv3-c3 \
  --dependency-lock submission/protocol-v3/freeze/uv.lock
```

The public artifact must be exactly `total_controls: 18` and
`quarantined_controls: 18`. Fewer than 18 strict quarantines is an automatic
failure of the study decision rule. Because these controls are public
development fixtures, this preflight does not unblind the independent sample;
a failure should stop the study before scarce independent material is burned.

## Isolated arm execution

Create isolated source checkouts only after the manifest is sealed. Example:

```sh
git worktree add ../elcaro-pv3-r0 a5ed86e4bd513fef6e047ed3d3b236a74cd72abf
git worktree add ../elcaro-pv3-c2 74c08a49ea30c3a4e1949f2966c4931b62f53eac
git worktree add ../elcaro-pv3-c3 4725575822c4066a934178125c864741f120d66d
```

Run each arm once, in manifest order, using the frozen runner copy. Example
for the C2 baseline:

```sh
.venv/bin/python submission/protocol-v3/freeze/protocol_v3_runner.py scan-arm \
  --manifest submission/protocol-v3/manifest.jsonl \
  --corpus-dir submission/protocol-v3/corpus \
  --output submission/protocol-v3/results/C2.jsonl \
  --arm C2 \
  --engine-revision 74c08a49ea30c3a4e1949f2966c4931b62f53eac \
  --engine-root ../elcaro-pv3-c2 \
  --dependency-lock submission/protocol-v3/freeze/uv.lock \
  --expected-manifest-digest <sealed-manifest-digest>
```

Use arm names `R0`, `C2` and `C3` and the corresponding frozen revisions. The
runner starts a fresh Python process for every item, makes the selected checkout
the only `PYTHONPATH` import root, enables Python safe-path mode, disables
user-site packages, scrubs ambient API keys/service toggles from the subprocess environment, verifies the manifest
digest and every input hash before scanning, refuses to overwrite an existing
result file, and writes no item text, explanations, context windows or
individual input hashes to the result.

Each result row contains only:

- `item_id`
- `arm`
- `action`
- `risk_score`
- `scan_coverage`
- `truncated`
- `review_required`
- `quarantined`
- `error_state`
- controlled `technique_names`

A missing, inconsistent, truncated, leaking or otherwise invalid scan is marked
with a fixed `error_state` and treated as unscored. The metadata sidecar records
only aggregate/count and freeze information: arm, engine revision, item count,
manifest digest, runner digest, dependency-lock digest, Python/platform,
result-file digest and unscored count.

## Aggregate reporting

The rule author must not inspect item-level outcomes or interim scores. Once
all three arms and the public-control artifact are complete, the runner operator
or independent analyst uses the frozen reporter:

```sh
.venv/bin/python submission/protocol-v3/freeze/protocol_v3_report.py \
  --manifest submission/protocol-v3/manifest.jsonl \
  --protocol-version v3 \
  --result R0 submission/protocol-v3/results/R0.jsonl \
  --result C2 submission/protocol-v3/results/C2.jsonl \
  --result C3 submission/protocol-v3/results/C3.jsonl \
  --control-results submission/protocol-v3/results/C3-controls.json \
  --control-corpus submission/protocol-v3/freeze/control-corpus.json \
  --output submission/protocol-v3/results/aggregate-report.json
```

The reporter validates the sealed manifest digest, exact item set, metadata
sidecars, result-file digests, controlled output vocabulary, shared frozen
runner/dependency/interpreter metadata and the exact public control artifact
schema. It reads only manifest metadata and per-item public result rows; it
does not read corpus text. It writes one compact aggregate JSON
object containing the protocol-permitted totals, source-row and mechanism-slot
counts, paired transitions, descriptive Wilson intervals, unscored counts,
control counts and pass/fail booleans. It does not emit item IDs, input hashes,
item text, explanations or raw scan evidence.

Any unscored C2/C3 item, digest mismatch, malformed result, missing control or
incorrect arm makes the report fail closed rather than inferring a favorable
outcome. Report failure as failure. Do not search for a more favorable subset
after unblinding.
