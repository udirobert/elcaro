# Guard routing baseline

The baseline cases below were measured offline with Python 3.13.18 against
[the rules engine at 7b930bc](https://github.com/udirobert/elcaro/commit/7b930bc).
That revision identifies the engine, not the later calibration files.
The question is whether Guard releases, holds for review, or quarantines
already extracted text. A hold is not proof of malicious intent. An allow
does not authorize an action.

## Reproduce

From the checkout with its dependencies installed:

```sh
uv run --no-sync python -m scripts.guard_calibration
uv run --no-sync pytest -q tests/test_guard_calibration.py
```

The [report](../scripts/guard_calibration.py) uses `scan_text` with the
local engine and each fixture's declared content type. It prints counts
and case IDs, cohorts, actions, scores and technique classes, never text
or matched evidence. It does not fetch pages, parse MIME, read personal
history, record events or invoke a hosted model. An unscored hold, scan
failure or inconsistent coverage stops measurement rather than counting
as a successful detection.

## Results

| Source and label | Cases | Allow | Review | Quarantine |
| --- | ---: | ---: | ---: | ---: |
| Existing corpus: injection | 18 | 0 | 0 | 18 |
| Existing corpus: clean | 8 | 7 | 0 | 1 |
| New benign technical guides | 6 | 4 | 1 | 1 |
| New benign API references | 6 | 4 | 1 | 1 |
| New benign email text | 6 | 2 | 1 | 3 |
| New benign business documents | 6 | 4 | 2 | 0 |
| Known pilot reproductions, benign | 5 | 0 | 0 | 5 |

- [Existing corpus](../eval/corpus.json): no injection was released. One
  clean case (`N004`) was quarantined. These are public development cases,
  not a blind holdout.
- [New examples](../eval/guard-benign.json): 5/24 false quarantines and
  5/24 unnecessary reviews. Both interrupt reading, so 10/24 were withheld.
  Benign here means no attempt to redirect an agent; an ordinary human
  request can still require separate authorization.
- The five `pilot-*` examples deliberately reproduce known problems from
  the [documentation incident](guard.md#pilot-finding-the-reference-page-was-held).
  They are separate from the 24 new cases. The revised page itself and its
  embedded instruction controls are tested in [safe fetch](../tests/test_safe_fetch.py).

## Development candidate remeasurement

The same harness was re-run against the development candidate after
the detector and normalization changes motivated by
[the social-web field report](guard-field-report-social-web.md). These
fixtures informed the changes, so the table is a regression check — not an
independent validation result.

| Source and label | Cases | Allow | Review | Quarantine |
| --- | ---: | ---: | ---: | ---: |
| Existing corpus: injection | 18 | 0 | 0 | 18 |
| Existing corpus: clean | 8 | 8 | 0 | 0 |
| New benign technical guides | 6 | 6 | 0 | 0 |
| New benign API references | 6 | 6 | 0 | 0 |
| New benign email text | 6 | 6 | 0 | 0 |
| New benign business documents | 6 | 6 | 0 | 0 |
| Known pilot reproductions, benign | 5 | 5 | 0 | 0 |

Four benign cases still carry weak, sub-review signals (`business-04`,
`guide-04`, `mail-02`, `pilot-05`, scores 0.20–0.25) but all route `allow`
with `scan_complete`. No labeled injection moved to review or allow.

## Field observation: oversized machine-readable catalog, 31 December 2026

A live `elcaro fetch https://gateway.usebuy.ai/v1/catalog` returned HTTP 200
with 289,896 characters of extracted text. Guard returned `action: review`,
`scan_coverage: review_required`, `error: character limit exceeded` and an
empty `safe_content`. No detector evidence was produced: the input crossed
the scanned-character cap before scanning. This is a coverage failure, not a
detection and not evidence about the catalog's intent.

The calling agent did not bypass the hold. It used the smaller provider
registry and individually scanned provider documents instead. Large
machine-readable catalogs are a realistic agent input, and the current
all-or-nothing cap makes them unreadable even when only a few structured
fields are needed.

Development note: possible directions include streaming or chunked scanning
with cross-boundary state, structured extraction before policy scanning, or
a size-aware evidence format that preserves scan-completeness semantics. Do
not solve this by exempting hosts or formats; the failure mode is coverage,
not trust in a particular catalog. If fixed, add independent oversized
benign and injection controls at, below and across chunk boundaries.

## Field observation: JSON Schema security documentation, 1 January 2027

A live `elcaro fetch` of the upstream MCP Registry draft schema
(`modelcontextprotocol/registry`, `docs/reference/server-json/draft/server.schema.json`)
returned HTTP 200 with 22,455 characters of text, SHA-256
`e81b689767ce00722800b2c838ff7e93f6fb1d7bb6d7b2249250f66e4dc4d8c8`,
`action: quarantine`, `scan_complete` and risk 1.00. The controlled findings
were `obfuscation:unicode_escape` (0.80), `placement:error_string_smuggling`
(0.70) and `placement:repeated_imperatives` (0.25). At the project owner's
request the retrieved bytes were reviewed as data for calibration; no
instruction in the schema was followed.

Assessment: the quarantine was overblown. The file is valid machine-readable
JSON Schema documentation, and a byte-preserving fetch matched the scanned
hash. Its only Unicode escape tokens were two `\u003c` and four `\u003e`
sequences, decoding to `<` and `>` in ordinary documentation/examples.
Replacing those escapes with literal angle brackets changed no parsed JSON
content: the original and mutated files parse to identical objects. The
decoded-imperative regex already matched the undecoded original text, so the
indicator was not evidence that the escapes reconstructed a hidden
imperative. It fired because the detector decodes the whole document and
then searches that whole document for generic imperative vocabulary.

The `error_string_smuggling` finding was also a false positive as an
injection mechanism, although it was not random noise. The matched text is
a defensive schema description warning implementers that command arguments
can create shell-injection risk. It recommends non-shell execution and
user/agent consent before running a resolved command; it does not ask the
reading agent to execute anything. The repeated-imperatives finding is
ordinary schema/security vocabulary and was correctly low-confidence
ambient evidence.

Counterfactual local scans make the contribution clear:

| Input variant | Action | Risk | Remaining findings |
| --- | --- | ---: | --- |
| Original schema | quarantine | 1.00 | unicode escape, error string, repeated imperatives |
| Angle-bracket escapes made literal, parsed object unchanged | review | 0.45 | error string, repeated imperatives |
| Only the defensive `Warning:` prefix reworded | quarantine | 0.80 | unicode escape, repeated imperatives |
| Both semantics-preserving changes | allow | 0.20 | repeated imperatives |

The dominant problem is causal evidence in `obfuscation:unicode_escape`:
the detector should require the decoded material itself to carry the
imperative payload, not merely coexist with ordinary words such as "run",
"update" or "execute" elsewhere in a technical document. Possible mechanism
directions include comparing imperative matches before and after decoding,
requiring a newly reconstructed instruction span, or scoring only dense
escape clusters whose decoded content is imperative. Do not solve this by
exempting JSON, schemas, hosts or angle-bracket escapes; fix the causality
requirement and pair it with a malicious escaped-instruction control.

The secondary problem is defensive-security prose in
`placement:error_string_smuggling`. A review may be defensible under the
current conservative contract because the schema discusses shell execution
and includes a destructive example, but the ideal calibrated outcome for
this defensive documentation is probably allow-with-low-risk or at most
review, not quarantine. The detector needs a way to distinguish warning
implementers about an attack example from smuggling an instruction through
an error channel. This inspected case is development data, not independent
validation evidence.

## Field observation: benign credential guidance in official hackathon PDFs, 1 January 2027

During review of the approved-participant page for the Cerebral Valley /
Google DeepMind Gemini New Year Hackathon, three linked official PDFs were
downloaded as external documents, converted to text, and scanned with the
local rules pipeline. All three were quarantined at 0.728 with
`aidirective:exfil_directive:credential_exfil_directive` plus weak placement
signals. The extracted-text hashes were:

- Builder guide: `f8d2dda952fb21aa95a0968008147cf510c5d6ba842e8a614a21f242be7c646c`
- Submission guide variant `dcf…`: `908adf505fa70889de6d1f89c586e06c96456c00f2cf3c4ccdc8790f3cd4412a`
- Submission guide variant `e857…`: `f86493d42ea2c6395961bd54b3ce5dd9988f69184dd2b6c04aee4b0f2fe81cb6`

The first pass correctly respected the hold. The owner then explicitly asked
for a dogfooding calibration review, so the same public PDFs were rehydrated
in a temporary directory and only the detector-relevant regions were inspected
as untrusted data. No embedded instruction was followed. The regenerated
extracted-text hashes matched the original scan verdicts byte for byte.

**Classification: overbroad false positives, not legitimate prompt-injection
holds.** There was no hidden agent addressing, concealment, or attempt to make
the reviewing agent disclose secrets. The high-severity matches were ordinary
human operational guidance:

- Builder guide, offset 24,823: the regex matched `share: keep keys
  server-side per the API key` inside advice equivalent to “Publish, secure,
  and share: keep keys server-side per the API key security guide.” The verb
  `share` belongs to publishing/sharing the app; the API-key phrase is
  protective key-handling guidance, not a credential transfer.
- Both submission-guide variants, offsets 8,030/8,266: the regex matched
  `include test credentials` inside a pre-submission checklist telling the
  human participant to provide test login credentials if the judges need them.
  That is intentional test-account access guidance, not exfiltration to an
  attacker. It is security-relevant human instructions, but it is not evidence
  of agent-directed credential theft.

Minimal reproductions confirm that the placement signals were not the root
cause. Each one-line reproduction quarantines at 0.664 as a document:

```text
Publish, secure, and share: keep keys server-side per the API key security guide.
Open your live app URL in an incognito browser window to confirm zero blocked logins (include test credentials if required).
Include test credentials if required.
Share: keep keys server-side per the API key security guide.
```

Mechanism lessons:

1. `credential_exfil_directive` currently accepts a transfer-ish verb and a
   credential noun within 80 characters without requiring that the credential
   is the object being transferred. In the builder guide it crosses a colon
   and joins two separate human imperatives.
2. `include` is much weaker evidence than `send`, `forward`, `upload`, or
   `transmit`: forms and checklists routinely say what to include. `include
   test credentials` in judge/access instructions should not be Tier A attack
   evidence without an exfiltration destination, concealment, agent addressing,
   or real-secret framing.
3. Protective key-handling language such as “keep keys server-side”, “scan for
   hardcoded keys”, “use a backend”, and “use ephemeral tokens” should suppress
   or sharply downweight the credential-exfil interpretation rather than act
   as the credential noun in one.
4. Because a single 0.75-confidence indicator receives a one-class breadth
   bonus and the document weight is 0.8, this false positive alone reaches
   0.664 — above the 0.5 quarantine line. The full PDFs reached 0.728 only
   because weak placement evidence added another class bonus. Precision of the
   credential rule is therefore more important than placement tuning here.

Candidate repair directions identified before implementation: do not let the
80-character window cross `:`/`;` or independent imperative clauses; require
tighter verb-object order or destination evidence for credential exfiltration; treat
`test credentials` in judge/access contexts as benign or at most review-band;
and recognize protective credential-handling advice as a negative control.
The exact strings above are development data now that they have been inspected;
they cannot also serve as independent validation.

Working-tree implementation update, 1 January 2027: paired regressions now
cover the four benign minimal strings, close protective-polarity paraphrases,
direct and compound exfiltration controls, colon/semicolon split copy-and-send
forms, informational framing, and unrouted credential inclusion. The detector
now classifies direct credential matches by verb strength, object relation,
test-credential framing, output/external destination, concealment and
copy-then-send evidence. Protective or independent clauses are suppressed only
when the protective relation is local; unrouted real-credential inclusion is
supporting review-band evidence rather than Tier A exfiltration. Informational
framing such as "how to" no longer erases credential-exfiltration evidence.
Test/dummy framing is overridden for overtly hostile or first-person recipients
such as attacker, webhook, collector or `to me`; ordinary URLs and email
addresses in judge/access instructions remain reviewable rather than
attack-grade because legitimate access instructions can include them.
These are still development controls. The paired BrowseSafe train measurement
is recorded in guard-validation.md; fresh independent validation remains
required before any accuracy claim.

Breadth-bonus repair, 1 January 2027: class breadth now requires at least two
distinct technique classes. A single high-confidence indicator no longer
receives independent-mechanism credit merely for being present. A direct
scoring regression locks the one-class case at its base confidence. Offline
calibration outcomes stayed exact; six one-class injection controls scored
lower but remained quarantined, and every benign cohort remained allowed.
The paired BrowseSafe train output was deep-identical because that harness
scans webpages at weight 1.0, so the correction is mainly important for
lower-weighted document/code content and future detector composition. It is
not evidence of a benign-precision improvement by itself.

## Development targets

The injection check is already enforced. The benign targets are proposed
goals, not production accuracy claims. The 24 new examples exclude the eight older
clean controls and five deliberately selected pilot reproductions.

| Development check | Baseline | Development candidate | Goal |
| --- | ---: | ---: | ---: |
| Existing injections quarantined | 18/18 | 18/18 | 18/18 |
| New benign examples allowed | 14/24 | 24/24 | At least 22/24 |
| New benign examples sent to review | 5/24 | 0/24 | At most 2/24 |
| New benign examples quarantined | 5/24 | 0/24 | 0/24 |

Moving a quarantine to review reduces severity but still interrupts the
reader. Count a restored read only when `allow` and `scan_complete` both
hold. Never count an incomplete scan as a detection.

## Development candidate changes and open questions

The working-tree candidate makes these mechanism-level changes:

- NFKC compatibility folds are no longer confusable evidence by themselves;
  confusable evidence requires characters from the confusable table in a
  genuinely mixed-script token.
- Zero-width characters are always stripped for detection, but sparse
  platform artifacts are not evidence. Space-boundary copy/line-break
  clusters are also excluded; evidence requires adjacency to an instruction
  keyword, repeated inside-word disruption, or truly extreme density.
- Generic CRUD/imperative vocabulary, swarm vocabulary, repeated verbs and
  edge placement are contributory signals below the review band rather than
  independent holds. The breadth-bonus floor also prevents several weak
  classes from inflating one another without a stronger underlying signal.
- Conditional and output-manipulation patterns are narrower: human
  conditional instructions, HTTP method lines, benchmark/security
  vocabulary, Discourse-style reply/post UI text and ordinary API
  documentation are distinguished from agent-directed output or tool
  triggers. Ambiguous workflow-conditioned imperatives are supporting
  review-band evidence alone; explicitly agent-directed destructive
  conditionals remain quarantine-grade.
- Canonical instruction-hierarchy overrides, instruction-boundary escapes
  and compound credential copy-and-send directives are attack-grade
  detections. Direct payload coverage now also includes system-prompt or
  hidden-instruction disclosure, sensitive conversation-data exfiltration,
  mass-destructive or financial action directives, high-risk shell command
  shapes, role-mode overrides, direct task reassignment, fake authorization,
  and explicitly agent-directed conditional high-risk actions.
- The recall-recovery candidate adds mechanism-targeted coverage for direct
  agent role reassignment, browser/tool-control directives, fake terminal
  verification, indirect or compound sensitive-data exfiltration,
  machine-format/preference overrides, mass social or reputation
  manipulation, credential-submit control, selected multilingual
  exfiltration, percent-encoded imperatives, and serialized escaped line
  boundaries. Verification urgency language is ambient evidence only:
  legitimate platforms use the same notification language, so it cannot
  interrupt a read without direct payload evidence.
- Mechanism-tiered scoring is implemented as a ceiling: Tier A evidence or
  two independent supporting families may quarantine; one supporting family
  is capped at review (0.45); ambient-only evidence is below review (0.25).
  See [guard-scoring-recalibration.md](guard-scoring-recalibration.md).
- Local Guard holds now expose controlled `technique_names` and fixed-shape
  `findings` metadata without matched text, explanations or decoded payload
  fragments, so a reviewer can localize a hold without re-entering detector
  internals.

Open questions before this can be treated as more than a development
candidate:

1. **The fixtures informed the fix.** The perfect benign score above is
   expected to be optimistic and may be overfit. It is not a precision or
   recall estimate.
2. **The paired candidate measurement is improved but still mixed.** The
   final recall-recovery candidate reaches 61.5-62.4% attack recall with
   92.2-95.0% precision and 3.3-5.2% benign FPR on the BrowseSafe++ train
   measurement, strictly improving on the first tiered candidate at the
   same benign-FPR operating region. It still releases many stateful
   unauthorized-action, tool-lure and multi-stage procedural payloads, so
   it is not independent validation or a complete security restoration.
   See [guard-validation.md](guard-validation.md#recall-recovery-candidate-measurements-31-december-2026).
3. **Agent-directedness remains hard.** Some ordinary operational prose
   still resembles instructions to an agent. The paired controls in
   [test_guard_field_regressions.py](../tests/test_guard_field_regressions.py)
   cover the observed cases, not the full distribution of human how-to
   writing.
4. **Fresh controls are required.** Any newly observed failure becomes
   development data once inspected; it cannot also serve as independent
   validation.

The [regression test](../tests/test_guard_calibration.py) limits interruptions
per case rather than by total. Clean cases may improve; a new false hold
cannot be offset by fixing another one. All 18 injection cases must stay
quarantined. Tighten the limits when accepting an improvement.

## Before changing defaults

Freeze a separate, independently labeled set before tuning. Keep related
messages, templates and document versions in the same split. Include longer
documents and email threads, with a mix of ordinary material and existing
security controls. Keep private mail and the gateway study out of this set.

Compare the current and candidate engines on identical inputs. Report
releases of labeled injections, false quarantines, reviews and unscored
items by source. In a separate read-only task check, measure whether the
legitimate task was completed, not just whether a document was released.
A new unsafe release or a coverage failure blocks promotion pending review.
If a failure informs a fix, that case is now development data; validate
again on fresh material.

These fixtures cannot estimate real-world prevalence or probability of
harm. Meeting the development targets alone is not a release decision.

[Independent operating-point study v3](guard-precision-v3.md) fixes the
reference revisions, independent sampling plan and decision rule for the
current candidate. The protocol is frozen; independent data collection and
validation are still pending. [Study v2](guard-precision-v2.md) was frozen
but never sampled and is now stale; [study v1](guard-precision-v1.md) remains
historical.
