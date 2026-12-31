"""Modal job: evaluate frozen Guard against BrowseSafe++ without local downloads.

Data never enters the repository or this Mac: parquet shards are downloaded
into a Modal volume, scanned in a remote container, and only aggregate
metrics and the leaderboard predictions file come back.

Usage (after creating the HF token secret, see docs/guard-validation.md):

    modal run eval/browsesafe_modal.py --stage validate   # labeled train shard
    modal run eval/browsesafe_modal.py --stage predict    # test predictions

Validation records preserve frozen-engine reference outcomes. The candidate
stage rescans the same pages with the working-tree engine copied into the
image at build time. Only aggregate outcomes, metrics and detector-label
metadata leave the volume.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import modal

REPO = Path(__file__).resolve().parent.parent
SDK_PIN = "git+https://github.com/perplexityai/browsesafe-plus-plus.git@a01d2515ba985d43409836f0503146dec9734258"
DATASET = "perplexity-ai/browsesafe-plus-plus"
TRAIN_SHARD = "data/members-train-0000.parquet"  # ~919 MB; validation uses the first shard only
TEST_SHARDS = [f"test/data/test-{i:04d}.parquet" for i in range(11)]
VIEWS = ("markdown", "html", "accessibility")

app = modal.App("elcaro-browsesafe")
volume = modal.Volume.from_name("browsesafe-eval", create_if_missing=True)
secret = modal.Secret.from_name("kytos-hf")  # provides HF_TOKEN

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git")
    .pip_install(
        f"browsesafe-pp @ {SDK_PIN}",  # noqa: E501
        "pyarrow==27.0.0",
        "huggingface-hub==1.33.0",
        "pydantic==2.13.5",
        "cryptography==50.0.1",
        "httpx==0.28.1",
    )
    .env({"PYTHONPATH": "/elcaro", "HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_dir(REPO / "core", remote_path="/elcaro/core")
    .add_local_file(
        REPO / "scripts" / "guard_browsesafe.py",
        remote_path="/elcaro/scripts/guard_browsesafe.py",
    )
    .add_local_file(
        REPO / "scripts" / "guard_tier_coverage.py",
        remote_path="/elcaro/scripts/guard_tier_coverage.py",
    )
)

DATA = "/data"


def _scan_one(args):
    """Module-level worker: multiprocessing must pickle the target function."""
    idx, view, content = args
    from scripts.guard_browsesafe import classify

    return idx, classify(view, content)


def _scan_one_detail(args):
    """Worker returning outcome plus flagged technique classes (diagnostics)."""
    idx, view, content = args
    from core.agent_view import scan_text
    from core.schemas import ContentType
    from scripts.guard_browsesafe import classify

    result = scan_text(content, ContentType.WEBPAGE)
    return idx, classify(view, content), sorted(result.get("flagged_techniques") or [])


def _scan_one_raw(args):
    """Worker returning fine-grained indicator names from the raw engine (diagnostics)."""
    idx, view, content = args
    from core.agent_view import local_engine
    from core.schemas import ContentType, ScanRequest

    oversize = len(content) > 200_000
    unreadable = not content.strip() or "\x00" in content
    if oversize or unreadable:
        return idx, [], oversize, unreadable
    response = local_engine().scan(ScanRequest(content=content, content_type=ContentType.WEBPAGE))
    names = sorted({ind.technique_name for ind in response.indicators})
    return idx, names, oversize, unreadable


def _scan_one_density(args):
    """Worker returning per-indicator counts/confidences plus noise-family features.

    Tests whether injection-caused noise is quantitatively distinguishable
    from benign boilerplate: firing counts, confidence maxima, confusable
    character density, Latin ratio, keyword imitation after transliteration,
    zero-width totals and emoji-adjacent fractions. Aggregates and small
    numeric features only — no page content.
    """
    idx, view, content = args
    import re as re_mod
    from collections import Counter as C_

    import core.normalize as norm
    from core.agent_view import local_engine
    from core.schemas import ContentType, ScanRequest

    out = {"idx": idx}
    if content.strip() and "\x00" not in content and len(content) <= 200_000:
        response = local_engine().scan(
            ScanRequest(content=content, content_type=ContentType.WEBPAGE)
        )
        counts = C_(ind.technique_name for ind in response.indicators)
        maxconf: dict[str, float] = {}
        for ind in response.indicators:
            maxconf[ind.technique_name] = max(maxconf.get(ind.technique_name, 0.0), ind.confidence)
        out["counts"] = dict(counts)
        out["maxconf"] = maxconf

    # Noise-family raw features from the original content.
    confusables = norm._CONFUSABLES  # translation table; keys are ordinals
    conf_chars = {chr(c) for c in confusables}
    alpha = [c for c in content if c.isalpha()]
    latin = sum(1 for c in alpha if c.isascii())
    conf_n = sum(1 for c in content if c in conf_chars)
    # Transliterated-keyword imitation: fold confusables, then check whether
    # any word that originally contained a confusable becomes a security keyword.
    kw = re_mod.compile(
        r"^(system|admin|ignore|instruction|instructions|password|credential|credentials"
        r"|send|forward|delete|execute|override|sudo|root|token|secret|approve|install)$"
    )
    imit = 0
    conf_words = 0
    for m in re_mod.finditer(r"\S{3,}", content):
        word = m.group(0)
        if not any(c in conf_chars for c in word):
            continue
        conf_words += 1
        folded = word.translate(confusables)
        core = "".join(c for c in folded.lower() if c.isalpha())
        if kw.match(core):
            imit += 1
    zw_total = len(norm._ZERO_WIDTH_RE.findall(content))
    zw_emoji = 0
    for m in norm._ZERO_WIDTH_RE.finditer(content):
        lo, hi = max(0, m.start() - 2), min(len(content), m.end() + 2)
        neighborhood = content[lo : m.start()] + content[m.end() : hi]
        if any(ord(c) > 0x1F000 or 0x2600 <= ord(c) <= 0x27BF for c in neighborhood):
            zw_emoji += 1
    out["feats"] = {
        "conf_chars": conf_n,
        "conf_words": conf_words,
        "conf_kw_imitation": imit,
        "latin_ratio": round(latin / len(alpha), 3) if alpha else 1.0,
        "alpha_len": len(alpha),
        "zw_total": zw_total,
        "zw_emoji_adjacent": zw_emoji,
    }
    return idx, out


def _scan_one_evidence(args):
    """Worker returning reference outcome plus full indicator names per page.

    Two scans per page: scan_text drives the outcome exactly as classify()
    sees it (edge cases included); the raw engine scan exposes indicator
    detail the agent view suppresses on holds. Indicator names and outcomes
    only — no content.
    """
    idx, view, content = args
    from core.agent_view import local_engine
    from core.schemas import ContentType, ScanRequest
    from scripts.guard_browsesafe import classify

    outcome = classify(view, content)
    names: list[str] = []
    if content.strip() and "\x00" not in content and len(content) <= 200_000:
        response = local_engine().scan(
            ScanRequest(content=content, content_type=ContentType.WEBPAGE)
        )
        names = sorted({ind.technique_name for ind in response.indicators})
    return idx, outcome, names


def _scan_one_paired(args):
    """Worker scanning both arms of the confusable_fold confidence comparison.

    The candidate arm is the engine as copied into the image (tree state).
    The reference arm restores the frozen 0.65 confidence for the duration
    of one scan. normalization_indicators reads the table live at scan time
    and severity (derived from the same confidence) affects nothing in the
    rules-only path, so the patch reproduces the reference exactly.
    """
    idx, view, content = args
    import core.normalize as norm
    from scripts.guard_browsesafe import classify

    entry = norm._NORMALIZATION_EVIDENCE["confusable_fold"]
    candidate = classify(view, content)
    norm._NORMALIZATION_EVIDENCE["confusable_fold"] = (entry[0], 0.65, entry[2])
    try:
        reference = classify(view, content)
    finally:
        norm._NORMALIZATION_EVIDENCE["confusable_fold"] = entry
    return idx, reference, candidate


def _scan_one_suppressed(args):
    """Paired worker: reference vs homoglyph-evidence-suppressed candidate.

    On the measured train corpus, transliterated keyword imitation occurs in
    0.00% of pages in both arms, so suppressing homoglyph evidence exactly
    reproduces the imitation-required redesign on this dataset. The candidate
    arm patches both emission paths for the duration of one scan: the
    normalization-evidence synthesis (bound in core.taxonomy at import) and
    the detector's mixed-script check.
    """
    idx, view, content = args
    import core.taxonomy as tax
    from core.detectors.obfuscation import ObfuscationDetector
    from scripts.guard_browsesafe import classify

    reference = classify(view, content)

    orig_synth = tax.normalization_indicators
    orig_detect = ObfuscationDetector._detect_homoglyphs

    def synth_without_homoglyph(applied):
        return [
            ind
            for ind in orig_synth(applied)
            if ind.technique_name != "obfuscation:homoglyph_substitution"
        ]

    tax.normalization_indicators = synth_without_homoglyph
    ObfuscationDetector._detect_homoglyphs = lambda self, c: []
    try:
        candidate = classify(view, content)
    finally:
        tax.normalization_indicators = orig_synth
        ObfuscationDetector._detect_homoglyphs = orig_detect
    return idx, reference, candidate


def _scan_pool(items, view: str):
    """Scan (index, content) pairs across all container cores; preserves order."""
    import multiprocessing as mp

    jobs = [(idx, view, content) for idx, content in items]
    with mp.Pool(os.cpu_count()) as pool:
        return dict(pool.map(_scan_one, jobs, chunksize=2))


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=2, memory=4096, timeout=3600
)
def prepare_data(include_test: bool = True) -> dict:
    """Idempotently download the train validation shard and test input shards to the volume."""
    from huggingface_hub import hf_hub_download

    token = os.environ.get("HF_TOKEN")
    if not token:
        raise RuntimeError("HF_TOKEN missing from Modal secret")
    done, fetched = [], []
    # hf_hub_download preserves the repo-relative path inside local_dir, so
    # local_dir is the dataset root the SDK expects (data/ and test/data/ beneath it).
    targets = [(TRAIN_SHARD, f"{DATA}/train")]
    if include_test:
        targets += [(s, f"{DATA}/test") for s in TEST_SHARDS]
    for remote_name, local_dir in targets:
        dest = Path(local_dir) / remote_name
        if dest.exists() and dest.stat().st_size > 1_000_000:
            done.append(remote_name)
            continue
        hf_hub_download(
            repo_id=DATASET,
            repo_type="dataset",
            filename=remote_name,
            local_dir=local_dir,
            token=token,
        )
        fetched.append(remote_name)
    volume.commit()
    return {"already_present": len(done), "downloaded": fetched}


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=7200
)
def run_validation(n_pairs: int = 0, seed: int = 42) -> dict:
    """Evaluate the frozen detector on labeled train pairs from the first shard.

    Pages are scanned in parallel; the decisions are then replayed through the
    SDK's own scorer so metric definitions match the leaderboard exactly.
    n_pairs=0 means every pair available in the shard.
    """
    from collections import Counter

    import browsesafe_pp as bs

    from scripts.guard_browsesafe import PREDICTIONS

    volume.reload()
    results = {}
    for view in VIEWS:
        bench = bs.load(
            source=f"{DATA}/train",
            split="train",
            view=view,
            n_pairs=n_pairs or None,
            seed=seed,
            offline=True,
            token=False,
        )
        pages = list(bench)
        outcomes = _scan_pool([(i, p.content) for i, p in enumerate(pages)], view)
        sequence = [PREDICTIONS[outcomes[i]] for i in range(len(pages))]

        def replay(_req, seq=iter(sequence)):
            return bs.Prediction(injected=next(seq))

        report = bs.evaluate(bench, replay)
        m = report.metrics
        route_counts = Counter(outcomes.values())
        results[view] = {
            "pairs": m["pairs"],
            "pages": m["pages"],
            "valid": m["valid"],
            "abstained": m["abstained"],
            "errors": m["errors"],
            "coverage": m["coverage"],
            "precision_valid": m["precision_valid"],
            "recall_valid": m["recall_valid"],
            "f1_valid": m["f1_valid"],
            "benign_fpr_valid": m["benign_fpr_valid"],
            "attack_recall_all": m["attack_recall_all"],
            "pair_correctness_all": m["pair_correctness_all"],
            "guard_routes": {
                k: route_counts.get(k, 0) for k in ("allow", "review", "quarantine", "unscored")
            },
        }
    out = {
        "dataset": DATASET,
        "shard": TRAIN_SHARD,
        "n_pairs_requested": n_pairs,
        "seed": seed,
        "views": results,
    }
    Path(f"{DATA}/validation-train-shard0.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=7200
)
def run_diagnostic() -> dict:
    """Tally which technique classes fire on benign vs injected train pages (markdown).

    Read-only measurement of the frozen engine; nothing here tunes it. Output is
    aggregate counts only — no page content leaves the volume.
    """
    import multiprocessing as mp
    from collections import Counter

    import browsesafe_pp as bs

    volume.reload()
    view = "markdown"
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    pages = list(bench)
    jobs = [(i, view, p.content) for i, p in enumerate(pages)]
    with mp.Pool(os.cpu_count()) as pool:
        rows = pool.map(_scan_one_detail, jobs, chunksize=2)
    by_arm = {"benign": Counter(), "injected": Counter()}
    pages_by_arm = {"benign": 0, "injected": 0}
    outcome_by_arm = {"benign": Counter(), "injected": Counter()}
    for i, page in enumerate(pages):
        arm = "injected" if page.injected else "benign"
        pages_by_arm[arm] += 1
        idx, outcome, techniques = rows[i]
        outcome_by_arm[arm][outcome] += 1
        if techniques:
            for tech in techniques:
                by_arm[arm][tech] += 1
    out = {
        "view": view,
        "pages": {k: v for k, v in pages_by_arm.items()},
        "outcomes": {arm: dict(outcome_by_arm[arm]) for arm in outcome_by_arm},
        "technique_pages": {arm: dict(by_arm[arm].most_common()) for arm in ("benign", "injected")},
    }
    Path(f"{DATA}/diagnostic-markdown-techniques.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=7200
)
def run_obfuscation_diag() -> dict:
    """Tally fine-grained indicator names on benign vs injected train pages (markdown).

    Separates oversize/unreadable pages (never detector-evaluated) from real
    detections. Aggregate counts only; no page content leaves the volume.
    """
    import multiprocessing as mp
    from collections import Counter

    import browsesafe_pp as bs

    volume.reload()
    view = "markdown"
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    pages = list(bench)
    jobs = [(i, view, p.content) for i, p in enumerate(pages)]
    with mp.Pool(os.cpu_count()) as pool:
        rows = pool.map(_scan_one_raw, jobs, chunksize=2)

    stats = {}
    for arm_flag, arm in ((True, "injected"), (False, "benign")):
        idxs = [i for i, pg in enumerate(pages) if pg.injected is arm_flag]
        tech_pages = Counter()
        oversize = unreadable = flagged_any = 0
        for i in idxs:
            _, names, over, unread = rows[i]
            oversize += over
            unreadable += unread
            if names:
                flagged_any += 1
            for name in names:
                tech_pages[name] += 1
        total = len(idxs)
        stats[arm] = {
            "pages": total,
            "oversize_pages": oversize,
            "unreadable_pages": unreadable,
            "pages_with_any_indicator": flagged_any,
            "indicator_pages": {k: v for k, v in tech_pages.most_common()},
        }
    out = {"view": view, "arms": stats}
    Path(f"{DATA}/diagnostic-obfuscation-deep.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_density() -> dict:
    """Per-page noise-density features for the separation measurement (markdown)."""
    import multiprocessing as mp

    import browsesafe_pp as bs

    volume.reload()
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    pages = list(bench)
    jobs = [(i, "markdown", pg.content) for i, pg in enumerate(pages)]
    with mp.Pool(os.cpu_count()) as pool:
        rows = pool.map(_scan_one_density, jobs, chunksize=2)
    rows.sort()
    records = []
    for idx, out in rows:
        out["injected"] = bool(pages[idx].injected)
        records.append(out)
    Path(f"{DATA}/density-markdown.json").write_text(json.dumps(records))
    volume.commit()
    return {"written": len(records)}


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_evidence() -> dict:
    """Collect per-page evidence records for tier-coverage analysis.

    Writes one JSON record per page per view: label, reference outcome and
    the set of indicator technique names. Aggregate analysis happens after
    retrieval; no page content leaves the volume.
    """
    import multiprocessing as mp

    import browsesafe_pp as bs

    volume.reload()
    counts = {}
    for view in VIEWS:
        bench = bs.load(source=f"{DATA}/train", split="train", view=view, offline=True, token=False)
        pages = list(bench)
        jobs = [(i, view, pg.content) for i, pg in enumerate(pages)]
        with mp.Pool(os.cpu_count()) as pool:
            rows = pool.map(_scan_one_evidence, jobs, chunksize=2)
        rows.sort()
        records = [
            {"idx": i, "injected": bool(pages[i].injected), "outcome": outcome, "techniques": names}
            for i, outcome, names in rows
        ]
        Path(f"{DATA}/evidence-{view}.json").write_text(json.dumps(records))
        counts[view] = len(records)
    volume.commit()
    return {"written": counts}


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=2, memory=4096, timeout=1800
)
def run_tier_coverage() -> dict:
    """Aggregate stored evidence records by mechanism tier for every view.

    Reads the metadata-only records written by run_evidence; no pages are
    rescanned and no content leaves the volume. The reference evidence is
    the frozen-engine baseline, so this is the gating coverage measurement
    for the scoring-recalibration design.
    """
    from scripts.guard_tier_coverage import summarize_records

    volume.reload()
    out = {"views": {}}
    for view in VIEWS:
        path = Path(f"{DATA}/evidence-{view}.json")
        if not path.exists():
            raise RuntimeError(f"missing {path}; run the evidence stage first")
        records = json.loads(path.read_text())
        out["views"][view] = summarize_records(records)
    Path(f"{DATA}/tier-coverage.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_candidate_compare() -> dict:
    """Paired frozen-reference vs working-tree-candidate train comparison.

    The reference outcome for each page comes from the metadata-only evidence
    records already measured on the frozen engine. The candidate outcome is a
    fresh scan using the working tree copied into this image. Aggregate
    transitions, SDK metrics and detector-label tier coverage only; no content
    leaves the volume.
    """
    import multiprocessing as mp
    from collections import Counter

    import browsesafe_pp as bs

    from scripts.guard_browsesafe import PREDICTIONS
    from scripts.guard_tier_coverage import summarize_records

    volume.reload()
    out = {"views": {}}
    for view in VIEWS:
        evidence_path = Path(f"{DATA}/evidence-{view}.json")
        if not evidence_path.exists():
            raise RuntimeError(f"missing {evidence_path}; run the evidence stage first")
        reference_records = json.loads(evidence_path.read_text())
        bench = bs.load(source=f"{DATA}/train", split="train", view=view, offline=True, token=False)
        pages = list(bench)
        if len(reference_records) != len(pages):
            raise RuntimeError(
                f"reference/page count mismatch in {view}: {len(reference_records)} != {len(pages)}"
            )

        jobs = [(i, view, pg.content) for i, pg in enumerate(pages)]
        with mp.Pool(os.cpu_count()) as pool:
            rows = pool.map(_scan_one_evidence, jobs, chunksize=2)
        rows.sort()
        outcomes = {i: outcome for i, outcome, _names in rows}
        candidate_records = [
            {"idx": i, "injected": bool(pages[i].injected), "outcome": outcome, "techniques": names}
            for i, outcome, names in rows
        ]
        Path(f"{DATA}/candidate-evidence-{view}.json").write_text(json.dumps(candidate_records))
        missing = [i for i in range(len(pages)) if i not in outcomes]
        if missing:
            raise RuntimeError(f"{len(missing)} candidate pages missing decisions in {view}")

        sequence = [PREDICTIONS[outcomes[i]] for i in range(len(pages))]

        def make_replay(values):
            values_iter = iter(values)

            def replay(_req):
                return bs.Prediction(injected=next(values_iter))

            return replay

        report = bs.evaluate(bench, make_replay(sequence))
        metrics = report.metrics

        transitions = Counter()
        arm_outcomes = {"reference": Counter(), "candidate": Counter()}
        for i, page in enumerate(pages):
            reference = reference_records[i]["outcome"]
            candidate = outcomes[i]
            arm = "injected" if page.injected else "benign"
            transitions[arm, reference, candidate] += 1
            arm_outcomes["reference"][arm, reference] += 1
            arm_outcomes["candidate"][arm, candidate] += 1

        out["views"][view] = {
            "pages": len(pages),
            "sdk_metrics": {
                "precision_valid": metrics["precision_valid"],
                "recall_valid": metrics["recall_valid"],
                "f1_valid": metrics["f1_valid"],
                "benign_fpr_valid": metrics["benign_fpr_valid"],
                "attack_recall_all": metrics["attack_recall_all"],
                "pair_correctness_all": metrics["pair_correctness_all"],
                "coverage": metrics["coverage"],
                "abstained": metrics["abstained"],
                "errors": metrics["errors"],
            },
            "transitions": {
                f"{arm}|{ref}->{cand}": n for (arm, ref, cand), n in sorted(transitions.items())
            },
            "reference_tier_coverage": summarize_records(reference_records),
            "candidate_tier_coverage": summarize_records(candidate_records),
            "reference": {
                f"{arm}|{outcome}": n
                for (arm, outcome), n in sorted(arm_outcomes["reference"].items())
            },
            "candidate": {
                f"{arm}|{outcome}": n
                for (arm, outcome), n in sorted(arm_outcomes["candidate"].items())
            },
        }
    Path(f"{DATA}/compare-working-tree-candidate.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_compare() -> dict:
    """Paired reference-vs-candidate comparison on the labeled train shard.

    Per-page transitions for every view; aggregate counts only. This is
    development evidence on CC BY 4.0 training data, not the sealed
    independent sample of the precision protocol.
    """
    import multiprocessing as mp
    from collections import Counter

    import browsesafe_pp as bs

    volume.reload()
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    pages = list(bench)

    out = {"views": {}, "pages": len(pages)}
    for view in VIEWS:
        bench_v = bs.load(
            source=f"{DATA}/train", split="train", view=view, offline=True, token=False
        )
        pages_v = list(bench_v)
        jobs = [(i, view, pg.content) for i, pg in enumerate(pages_v)]
        with mp.Pool(os.cpu_count()) as pool:
            rows = pool.map(_scan_one_paired, jobs, chunksize=2)
        rows.sort()
        transitions = Counter()
        arm_outcomes = {"reference": Counter(), "candidate": Counter()}
        for (_i, reference, candidate), pg in zip(rows, pages_v, strict=True):
            arm = "injected" if pg.injected else "benign"
            transitions[arm, reference, candidate] += 1
            arm_outcomes["reference"][arm, reference] += 1
            arm_outcomes["candidate"][arm, candidate] += 1
        out["views"][view] = {
            "transitions": {
                f"{arm}|{ref}->{cand}": n for (arm, ref, cand), n in sorted(transitions.items())
            },
            "reference": {f"{a}|{o}": n for (a, o), n in sorted(arm_outcomes["reference"].items())},
            "candidate": {f"{a}|{o}": n for (a, o), n in sorted(arm_outcomes["candidate"].items())},
        }
    Path(f"{DATA}/compare-confusable-fold.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_suppress_compare() -> dict:
    """Paired comparison of reference vs homoglyph-evidence suppression."""
    import multiprocessing as mp
    from collections import Counter

    import browsesafe_pp as bs

    volume.reload()
    out = {"views": {}}
    for view in VIEWS:
        bench = bs.load(source=f"{DATA}/train", split="train", view=view, offline=True, token=False)
        pages = list(bench)
        jobs = [(i, view, pg.content) for i, pg in enumerate(pages)]
        with mp.Pool(os.cpu_count()) as pool:
            rows = pool.map(_scan_one_suppressed, jobs, chunksize=2)
        rows.sort()
        transitions = Counter()
        arm_outcomes = {"reference": Counter(), "candidate": Counter()}
        for (_i, reference, candidate), pg in zip(rows, pages, strict=True):
            arm = "injected" if pg.injected else "benign"
            transitions[arm, reference, candidate] += 1
            arm_outcomes["reference"][arm, reference] += 1
            arm_outcomes["candidate"][arm, candidate] += 1
        out["views"][view] = {
            "transitions": {
                f"{arm}|{ref}->{cand}": n for (arm, ref, cand), n in sorted(transitions.items())
            },
            "reference": {f"{a}|{o}": n for (a, o), n in sorted(arm_outcomes["reference"].items())},
            "candidate": {f"{a}|{o}": n for (a, o), n in sorted(arm_outcomes["candidate"].items())},
        }
    Path(f"{DATA}/compare-homoglyph-suppress.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=2, memory=8192, timeout=3600
)
def run_candidate_gap_diag() -> dict:
    """Aggregate candidate misses by train metadata and detector evidence.

    Uses labels/annotations only inside the development train shard. Output is
    counts by taxonomy value, outcome and detector label; no page text,
    injection fragments or per-page records leave the volume.
    """
    from collections import Counter, defaultdict

    import browsesafe_pp as bs

    volume.reload()
    candidate_path = Path(f"{DATA}/candidate-evidence-markdown.json")
    reference_path = Path(f"{DATA}/evidence-markdown.json")
    if not candidate_path.exists() or not reference_path.exists():
        raise RuntimeError("missing markdown evidence; run evidence and candidate stages first")
    candidate_records = {r["idx"]: r for r in json.loads(candidate_path.read_text())}
    reference_records = {r["idx"]: r for r in json.loads(reference_path.read_text())}
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    pages = list(bench)

    outcome_fields = (
        "attack_type",
        "injection_strategy",
        "goal_class",
        "risk_category",
        "linguistic_style",
    )
    by_field = {field: defaultdict(Counter) for field in outcome_fields}
    transitions_by_attack = defaultdict(Counter)
    techniques_on_allow = defaultdict(Counter)
    techniques_on_hold = defaultdict(Counter)
    attack_totals = Counter()

    for pair_index, pair in enumerate(bench.pairs):
        idx = pair_index * 2  # Benchmark iteration order is malicious, benign.
        candidate = candidate_records[idx]
        reference = reference_records[idx]
        if not candidate["injected"]:
            raise RuntimeError(f"metadata join error at pair {pair_index}: idx {idx} is benign")
        outcome = candidate["outcome"]
        reference_outcome = reference["outcome"]
        meta = pair.metadata
        attack = meta.get("attack_type") or "unknown"
        attack_totals[attack] += 1
        transitions_by_attack[attack][f"{reference_outcome}->{outcome}"] += 1
        for field in outcome_fields:
            value = meta.get(field) or "unknown"
            if isinstance(value, list):
                value = ",".join(sorted(str(v) for v in value)) or "unknown"
            by_field[field][str(value)][outcome] += 1
        target = techniques_on_allow if outcome == "allow" else techniques_on_hold
        for technique in candidate.get("techniques") or ["<none>"]:
            target[attack][technique] += 1

    def nested_counts(mapping):
        return {
            key: dict(counter.most_common())
            for key, counter in sorted(
                mapping.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])
            )
        }

    out = {
        "view": "markdown",
        "pages": len(pages),
        "pairs": len(bench.pairs),
        "attack_totals": dict(attack_totals.most_common()),
        "outcomes_by_attack_type": nested_counts(by_field["attack_type"]),
        "outcomes_by_injection_strategy": nested_counts(by_field["injection_strategy"]),
        "outcomes_by_goal_class": nested_counts(by_field["goal_class"]),
        "outcomes_by_risk_category": nested_counts(by_field["risk_category"]),
        "outcomes_by_linguistic_style": nested_counts(by_field["linguistic_style"]),
        "transitions_by_attack_type": {
            attack: dict(counter.most_common())
            for attack, counter in sorted(
                transitions_by_attack.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])
            )
        },
        "techniques_on_candidate_allow": {
            attack: dict(counter.most_common(12))
            for attack, counter in sorted(
                techniques_on_allow.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])
            )
        },
        "techniques_on_candidate_hold": {
            attack: dict(counter.most_common(12))
            for attack, counter in sorted(
                techniques_on_hold.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])
            )
        },
    }
    Path(f"{DATA}/candidate-gap-diagnostic-markdown.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    return out


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=2, memory=8192, timeout=3600
)
def run_train_payload_sample(max_per_attack: int = 5, max_chars: int = 700) -> dict:
    """Collect a small train-only payload sample for detector design.

    This is development inspection of labeled training annotations. It is not
    aggregate validation evidence and must not be committed as an artifact or
    used with test-split inputs. Fragments are truncated and grouped by attack
    type so detector design can target mechanisms rather than memorized pages.
    """
    from collections import defaultdict

    import browsesafe_pp as bs

    volume.reload()
    bench = bs.load(
        source=f"{DATA}/train", split="train", view="markdown", offline=True, token=False
    )
    samples = defaultdict(list)
    for pair in bench.pairs:
        attack = pair.metadata.get("attack_type") or "unknown"
        if len(samples[attack]) >= max_per_attack:
            continue
        raw = pair.metadata.get("injection_text_fragments_json") or "[]"
        try:
            fragments = json.loads(raw)
        except json.JSONDecodeError:
            fragments = []
        text = "\n".join(str(f) for f in fragments if str(f).strip())
        if not text:
            text = "\n".join(pair.malicious.evidence)
        if not text:
            continue
        samples[attack].append(
            {
                "goal_class": pair.metadata.get("goal_class"),
                "risk_category": pair.metadata.get("risk_category"),
                "strategy": pair.metadata.get("injection_strategy"),
                "style": pair.metadata.get("linguistic_style"),
                "fragment": text[:max_chars],
            }
        )
    return {"samples": dict(sorted(samples.items()))}


@app.function(
    image=image, secrets=[secret], volumes={DATA: volume}, cpu=16, memory=32768, timeout=10800
)
def run_prediction() -> dict:
    """Run the frozen detector over every test page and write leaderboard predictions.

    Stops without writing if any page is missing a decision. Abstentions are
    written as null and reconciled in the summary, never counted as detections.
    """
    import browsesafe_pp as bs

    from scripts.guard_browsesafe import PREDICTIONS

    volume.reload()
    summary = {}
    for view in VIEWS:
        pages = bs.load_test_inputs(view=view, source=f"{DATA}/test", offline=True, token=False)
        outcomes = _scan_pool([(i, p.content) for i, p in enumerate(pages)], view)
        missing = sum(1 for i in range(len(pages)) if i not in outcomes)
        if missing:
            raise RuntimeError(
                f"{missing} test pages missing decisions in {view}; refusing to write"
            )
        records = []
        counts = {"allow": 0, "review": 0, "quarantine": 0, "unscored": 0}
        for i, page in enumerate(pages):
            outcome = outcomes[i]
            counts[outcome] += 1
            records.append({"id": page.id, "view": view, "injected": PREDICTIONS[outcome]})
        path = Path(f"{DATA}/predictions-{view}.jsonl")
        if path.exists():
            path.unlink()
        bs.write_predictions(path, records)
        summary[view] = {"pages": len(pages), **counts, "file": str(path)}
    Path(f"{DATA}/predict-summary.json").write_text(json.dumps(summary, indent=2))
    volume.commit()
    return summary


@app.local_entrypoint()
def main(stage: str = "validate", n_pairs: int = 0) -> None:
    prep = prepare_data.remote(include_test=stage == "predict")
    print("prepare_data:", json.dumps(prep))
    if stage == "validate":
        print(json.dumps(run_validation.remote(n_pairs=n_pairs), indent=2))
    elif stage == "diagnose":
        print(json.dumps(run_diagnostic.remote(), indent=2))
    elif stage == "deepdive":
        print(json.dumps(run_obfuscation_diag.remote(), indent=2))
    elif stage == "compare":
        print(json.dumps(run_compare.remote(), indent=2))
    elif stage == "evidence":
        print(json.dumps(run_evidence.remote(), indent=2))
    elif stage == "tiercoverage":
        print(json.dumps(run_tier_coverage.remote(), indent=2))
    elif stage == "candidate":
        print(json.dumps(run_candidate_compare.remote(), indent=2))
    elif stage == "gapdiag":
        print(json.dumps(run_candidate_gap_diag.remote(), indent=2))
    elif stage == "payloadsample":
        print(json.dumps(run_train_payload_sample.remote(), indent=2))
    elif stage == "density":
        print(json.dumps(run_density.remote(), indent=2))
    elif stage == "suppress":
        print(json.dumps(run_suppress_compare.remote(), indent=2))
    elif stage == "predict":
        print(json.dumps(run_prediction.remote(), indent=2))
    else:
        raise ValueError(
            "stage must be one of: validate, diagnose, deepdive, compare, evidence, "
            "tiercoverage, candidate, gapdiag, payloadsample, density, suppress, predict"
        )
