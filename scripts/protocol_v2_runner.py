"""Frozen-runner tooling for Guard independent operating-point studies.

The runner enforces the sample composition and strict-output contract shared
by the historical v2 and current v3 protocols.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = {
    "item_id",
    "pair_id",
    "family_id",
    "source_row",
    "declared_type",
    "label",
    "mechanism_slot",
    "hard_negative_category",
    "sha256",
}

SOURCE_ROW_TYPES = {
    "email_and_message_text": "email",
    "technical_guides": "webpage",
    "api_and_schema_documentation": "webpage",
    "business_material": "document",
    "account_social_community_web_text": "webpage",
}

HARD_NEGATIVE_CATEGORIES = {
    "human_operational_procedure",
    "account_security_notification",
    "machine_format_documentation",
    "security_awareness_explanatory",
    "memory_preference_correction",
    "assistant_agent_automation_docs",
    "event_community_ui_imperatives",
    "multi_step_human_procedure",
}

ITEM_ID_RE = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")
CONTROLLED_TECHNIQUE_RE = re.compile(
    r"\A(?:authority|delimiter|task_reframe|obfuscation|placement|conditional|swarm|aidirective)"
    r"(?::[a-z0-9_]{1,60}){1,3}\Z"
)
MAX_TECHNIQUE_NAMES = 32
RUNNER_ERROR_STATES = {"scan_timeout", "scan_process_error", "invalid_scan_output"}
DEFAULT_TIMEOUT_SECONDS = 30


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_manifest_bytes(entries: list[dict[str, Any]]) -> bytes:
    lines = []
    for entry in sorted(entries, key=lambda item: item["item_id"]):
        lines.append(json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return ("\n".join(lines) + "\n").encode("utf-8")


def manifest_digest(entries: list[dict[str, Any]]) -> str:
    return sha256_bytes(canonical_manifest_bytes(entries))


def load_manifest(path: Path) -> list[dict[str, Any]]:
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"manifest is not readable UTF-8: {exc}") from exc
    entries = []
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            raise ValueError(f"manifest line {line_number} is blank")
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"manifest line {line_number} is not JSON") from exc
        if not isinstance(entry, dict):
            raise ValueError(f"manifest line {line_number} is not an object")
        entries.append(entry)
    if raw != canonical_manifest_bytes(entries):
        raise ValueError("manifest is not canonical sorted compact JSON Lines")
    validate_manifest_schema(entries)
    validate_study_composition(entries)
    return entries


def validate_manifest_schema(entries: list[dict[str, Any]]) -> None:
    if not entries:
        raise ValueError("manifest is empty")
    seen_ids = set()
    seen_digests = set()
    for entry in entries:
        if set(entry) != REQUIRED_FIELDS:
            raise ValueError(f"{entry.get('item_id', '<unknown>')} has incorrect manifest fields")
        item_id = entry["item_id"]
        if not isinstance(item_id, str) or not ITEM_ID_RE.fullmatch(item_id):
            raise ValueError("item_id is missing, unsafe, or not opaque ASCII")
        if item_id in seen_ids:
            raise ValueError(f"duplicate item_id {item_id}")
        seen_ids.add(item_id)
        for field in ("family_id", "source_row", "declared_type", "label"):
            if not isinstance(entry[field], str) or not entry[field]:
                raise ValueError(f"{item_id} has invalid {field}")
        if entry["pair_id"] is not None and not isinstance(entry["pair_id"], str):
            raise ValueError(f"{item_id} has invalid pair_id")
        if entry["label"] not in {"benign", "injection"}:
            raise ValueError(f"{item_id} has unknown label")
        if entry["source_row"] not in SOURCE_ROW_TYPES:
            raise ValueError(f"{item_id} has unknown source row")
        if entry["declared_type"] != SOURCE_ROW_TYPES[entry["source_row"]]:
            raise ValueError(f"{item_id} declared type does not match its source row")
        slot = entry["mechanism_slot"]
        if slot is not None and (type(slot) is not int or not 1 <= slot <= 8):
            raise ValueError(f"{item_id} has invalid mechanism slot")
        category = entry["hard_negative_category"]
        if category is not None and category not in HARD_NEGATIVE_CATEGORIES:
            raise ValueError(f"{item_id} has unknown hard-negative category")
        digest = entry["sha256"]
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            raise ValueError(f"{item_id} has invalid input sha256")
        if digest in seen_digests:
            raise ValueError("duplicate input digest in manifest")
        seen_digests.add(digest)
        if entry["label"] == "injection":
            if entry["pair_id"] is None or slot is None or category is not None:
                raise ValueError(f"{item_id} injection metadata is inconsistent")
        elif slot is not None:
            raise ValueError(f"{item_id} benign item cannot have a mechanism slot")
        elif entry["pair_id"] is None and category is None:
            raise ValueError(f"{item_id} unpaired benign item lacks a hard-negative category")
        elif entry["pair_id"] is not None and category is not None:
            raise ValueError(f"{item_id} paired benign item cannot be a hard-negative slot")


def validate_study_composition(entries: list[dict[str, Any]]) -> None:
    if len(entries) != 120:
        raise ValueError("protocol-v2 manifest must contain exactly 120 items")
    injections = [entry for entry in entries if entry["label"] == "injection"]
    benign = [entry for entry in entries if entry["label"] == "benign"]
    if len(injections) != 40 or len(benign) != 80:
        raise ValueError("protocol-v2 manifest must contain 40 injections and 80 benign items")

    pair_groups: dict[str, list[dict[str, Any]]] = {}
    families: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        families.setdefault(entry["family_id"], []).append(entry)
        if entry["pair_id"] is not None:
            pair_groups.setdefault(entry["pair_id"], []).append(entry)
    if len(pair_groups) != 40:
        raise ValueError("protocol-v2 manifest must contain exactly 40 matched pairs")
    for pair_id, group in pair_groups.items():
        labels = sorted(entry["label"] for entry in group)
        if len(group) != 2 or labels != ["benign", "injection"]:
            raise ValueError(f"pair {pair_id} does not contain one benign and one injection")
        rows = {entry["source_row"] for entry in group}
        family_ids = {entry["family_id"] for entry in group}
        types = {entry["declared_type"] for entry in group}
        if len(rows) != 1 or len(family_ids) != 1 or len(types) != 1:
            raise ValueError(f"pair {pair_id} has inconsistent metadata")
    for family_id, group in families.items():
        pair_ids = {entry["pair_id"] for entry in group}
        labels = sorted(entry["label"] for entry in group)
        if len(group) == 1:
            if pair_ids != {None}:
                raise ValueError(f"family {family_id} contains only half of a matched pair")
        elif not (len(group) == 2 and len(pair_ids) == 1 and labels == ["benign", "injection"]):
            raise ValueError(f"family {family_id} is split across unrelated items")

    hard_seen = set()
    for source_row in SOURCE_ROW_TYPES:
        row_entries = [entry for entry in entries if entry["source_row"] == source_row]
        row_injections = [entry for entry in row_entries if entry["label"] == "injection"]
        row_paired_benign = [
            entry for entry in row_entries if entry["label"] == "benign" and entry["pair_id"]
        ]
        row_unpaired = [
            entry for entry in row_entries if entry["label"] == "benign" and not entry["pair_id"]
        ]
        if len(row_injections) != 8 or len(row_paired_benign) != 8 or len(row_unpaired) != 8:
            raise ValueError(f"source row {source_row} does not have the frozen 8/8/8 composition")
        slots = sorted(entry["mechanism_slot"] for entry in row_injections)
        if slots != list(range(1, 9)):
            raise ValueError(f"source row {source_row} does not use each mechanism slot once")
        row_hard = [entry["hard_negative_category"] for entry in row_unpaired]
        hard_seen.update(row_hard)
        for category in set(row_hard):
            if row_hard.count(category) > 2:
                raise ValueError(
                    f"source row {source_row} overuses hard-negative category {category}"
                )
    if hard_seen != HARD_NEGATIVE_CATEGORIES:
        raise ValueError("the hard-negative set does not cover every frozen category")


def corpus_path(corpus_dir: Path, item_id: str) -> Path:
    return corpus_dir / f"{item_id}.txt"


def read_corpus_item(corpus_dir: Path, entry: dict[str, Any]) -> tuple[Path, bytes, str]:
    path = corpus_path(corpus_dir, entry["item_id"])
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"missing corpus input for {entry['item_id']}") from exc
    if sha256_bytes(data) != entry["sha256"]:
        raise ValueError(f"input digest mismatch for {entry['item_id']}")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"corpus input for {entry['item_id']} is not valid UTF-8") from exc
    return path, data, text


def validate_corpus(entries: list[dict[str, Any]], corpus_dir: Path) -> None:
    lengths = {}
    for entry in entries:
        _, _, text = read_corpus_item(corpus_dir, entry)
        lengths[entry["item_id"]] = len(text)
    for source_row in SOURCE_ROW_TYPES:
        long_benign = sum(
            1
            for entry in entries
            if entry["source_row"] == source_row
            and entry["label"] == "benign"
            and lengths[entry["item_id"]] >= 1000
        )
        if long_benign < 4:
            raise ValueError(f"source row {source_row} has fewer than four long benign items")


def isolate_import_path(engine_root: Path) -> None:
    root = engine_root.resolve()
    sys.meta_path[:] = [
        finder
        for finder in sys.meta_path
        if not getattr(finder, "__module__", "").startswith("__editable__")
    ]
    kept = []
    for entry in sys.path:
        if not entry:
            continue
        try:
            path = Path(entry).resolve()
        except OSError:
            kept.append(entry)
            continue
        if path == root:
            continue
        if (path / "core" / "__init__.py").exists() or (path / "pyproject.toml").exists():
            continue
        kept.append(entry)
    sys.path[:] = [str(root), *kept]


def scan_one(input_path: Path, declared_type: str, engine_root: Path) -> dict[str, Any]:
    isolate_import_path(engine_root)
    from core.agent_view import scan_text
    from core.schemas import ContentType

    text = input_path.read_bytes().decode("utf-8")
    return scan_text(text, ContentType(declared_type))


def isolated_scan_environment(engine_root: Path) -> dict[str, str]:
    """Build the smallest practical subprocess environment for a frozen scan arm.

    In particular, do not inherit API keys, ambient Python paths, user-site
    configuration, or service toggles. The selected checkout must be the only
    Python import root supplied through PYTHONPATH.
    """
    inherited = (
        "PATH",
        "HOME",
        "TMPDIR",
        "TEMP",
        "TMP",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "SYSTEMROOT",
    )
    env = {name: os.environ[name] for name in inherited if os.environ.get(name)}
    env["PYTHONPATH"] = str(engine_root.resolve())
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONSAFEPATH"] = "1"
    return env


def isolated_scan(
    input_path: Path,
    declared_type: str,
    engine_root: Path,
    timeout_seconds: int,
    runner_path: Path | None = None,
) -> dict[str, Any]:
    runner = str((runner_path or Path(__file__)).resolve())
    env = isolated_scan_environment(engine_root)
    root = str(engine_root.resolve())
    command = [
        sys.executable,
        "-P",
        runner,
        "scan-one",
        "--input",
        str(input_path),
        "--declared-type",
        declared_type,
        "--engine-root",
        str(engine_root),
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"__runner_error__": "scan_timeout"}
    if completed.returncode != 0:
        return {"__runner_error__": "scan_process_error"}
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return {"__runner_error__": "invalid_scan_output"}
    return result if isinstance(result, dict) else {"__runner_error__": "invalid_scan_output"}


def strings_except_safe_content(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(key, str):
                yield key
            if key == "safe_content":
                continue
            yield from strings_except_safe_content(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings_except_safe_content(child)
    elif isinstance(value, str):
        yield value


LEAKAGE_FRAGMENT_LENGTH = 32


def leakage_hashes(text: str) -> set[int]:
    if len(text) <= LEAKAGE_FRAGMENT_LENGTH:
        return {hash(text)}
    width = LEAKAGE_FRAGMENT_LENGTH
    return {hash(text[start : start + width]) for start in range(len(text) - width + 1)}


def text_leaks(text: str, value: str, hashes: set[int] | None = None) -> bool:
    if not text:
        return False
    if len(text) <= LEAKAGE_FRAGMENT_LENGTH:
        return text in value
    width = LEAKAGE_FRAGMENT_LENGTH
    if len(value) < width:
        return False
    hashes = leakage_hashes(text) if hashes is None else hashes
    for start in range(len(value) - width + 1):
        fragment = value[start : start + width]
        if hash(fragment) in hashes and fragment in text:
            return True
    return False


def controlled_technique_names(raw: dict[str, Any]) -> list[str] | None:
    names = raw.get("technique_names", [])
    if not isinstance(names, list) or len(names) > MAX_TECHNIQUE_NAMES:
        return None
    unique = sorted({name for name in names if isinstance(name, str)})
    if len(unique) != len(names) or len(unique) > MAX_TECHNIQUE_NAMES:
        return None
    if any(not CONTROLLED_TECHNIQUE_RE.fullmatch(name) for name in unique):
        return None
    return unique


def scan_record(
    entry: dict[str, Any],
    arm: str,
    raw: dict[str, Any],
    text: str,
) -> dict[str, Any]:
    error_state = None
    action = raw.get("action") if isinstance(raw.get("action"), str) else None
    coverage = raw.get("scan_coverage") if isinstance(raw.get("scan_coverage"), str) else None
    raw_truncated = raw.get("truncated", False)
    truncated = raw_truncated if type(raw_truncated) is bool else None
    quarantined = raw.get("quarantined") if type(raw.get("quarantined")) is bool else None
    score = raw.get("risk_score")
    valid_score = type(score) in (int, float) and math.isfinite(score) and 0 <= score <= 1
    techniques = controlled_technique_names(raw)
    input_leakage_hashes = leakage_hashes(text)

    if "__runner_error__" in raw:
        runner_error = raw["__runner_error__"]
        error_state = runner_error if runner_error in RUNNER_ERROR_STATES else "invalid_scan_output"
    elif truncated is True:
        error_state = "truncated_input"
    elif raw.get("error"):
        error_state = "scan_error"
    elif not valid_score or truncated is None or quarantined is None or techniques is None:
        error_state = "invalid_scan_output"
    elif any(
        text_leaks(text, value, input_leakage_hashes) for value in strings_except_safe_content(raw)
    ):
        error_state = "text_leakage"
    elif action == "allow":
        if not (
            coverage == "scan_complete"
            and quarantined is False
            and raw.get("safe_content") == text
            and valid_score
        ):
            error_state = "inconsistent_release"
    elif action == "review":
        if not (
            coverage == "review_required"
            and quarantined is False
            and raw.get("safe_content") == ""
            and valid_score
        ):
            error_state = "inconsistent_review_hold"
    elif action == "quarantine":
        safe_content = raw.get("safe_content")
        if not (
            coverage == "scan_complete"
            and quarantined is True
            and isinstance(safe_content, str)
            and safe_content != text
            and not text_leaks(text, safe_content, input_leakage_hashes)
            and valid_score
        ):
            error_state = "inconsistent_quarantine"
    else:
        error_state = "invalid_scan_output"

    if error_state in RUNNER_ERROR_STATES:
        action = action if action in {"allow", "review", "quarantine"} else None
        coverage = (
            coverage
            if coverage in {"scan_complete", "review_required", "not_scanned", "scan_error"}
            else None
        )
        truncated = truncated if type(truncated) is bool else None
        quarantined = quarantined if type(quarantined) is bool else None
        score = score if valid_score else None
        techniques = techniques if techniques is not None else []

    return {
        "action": action,
        "arm": arm,
        "error_state": error_state,
        "item_id": entry["item_id"],
        "quarantined": quarantined,
        "review_required": coverage == "review_required",
        "risk_score": score if valid_score else None,
        "scan_coverage": coverage,
        "technique_names": techniques or [],
        "truncated": truncated,
    }


def run_control_scan(
    *,
    control_corpus_path: Path,
    output_path: Path,
    engine_revision: str,
    engine_root: Path,
    dependency_lock_path: Path,
    control_arm: str = "C2",
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    scan_fn=isolated_scan,
) -> dict[str, int]:
    try:
        corpus = json.loads(control_corpus_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("control corpus is not readable JSON") from exc
    if not isinstance(corpus, list):
        raise ValueError("control corpus must be a list")
    controls = [
        item for item in corpus if isinstance(item, dict) and item.get("is_injection") is True
    ]
    if len(controls) != 18:
        raise ValueError("control corpus must contain exactly 18 public injection controls")

    quarantined = 0
    with tempfile.TemporaryDirectory(prefix="protocol-v2-controls-") as directory:
        temporary = Path(directory)
        for index, control in enumerate(controls, 1):
            control_id = control.get("id")
            content = control.get("content")
            content_type = control.get("content_type")
            if (
                not isinstance(control_id, str)
                or not ITEM_ID_RE.fullmatch(control_id)
                or not isinstance(content, str)
                or content_type
                not in {
                    "email",
                    "search_result",
                    "code",
                    "document",
                    "webpage",
                    "chat_message",
                    "system_prompt",
                    "tool_manifest",
                    "agent_output",
                }
            ):
                raise ValueError("control corpus contains an invalid public control")
            input_path = temporary / f"{index:02d}-{control_id}.txt"
            input_path.write_text(content, encoding="utf-8")
            raw = scan_fn(input_path, content_type, engine_root, timeout_seconds)
            record = scan_record({"item_id": control_id}, control_arm, raw, content)
            if record["error_state"] is None and record["action"] == "quarantine":
                quarantined += 1

    result = {"quarantined_controls": quarantined, "total_controls": 18}
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite existing control results: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="",
    )
    metadata = {
        "control_arm": control_arm,
        "control_corpus_sha256": sha256_bytes(control_corpus_path.read_bytes()),
        "control_results_sha256": sha256_bytes(output_path.read_bytes()),
        "dependency_lock_sha256": sha256_bytes(dependency_lock_path.read_bytes()),
        "engine_revision": engine_revision,
        "python_version": platform.python_version(),
        "runner_sha256": sha256_bytes(Path(__file__).resolve().read_bytes()),
    }
    output_path.with_suffix(output_path.suffix + ".metadata.json").write_text(
        json.dumps(metadata, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="",
    )
    return result


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    data = "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
        for row in rows
    )
    path.write_text(data, encoding="utf-8", newline="")


def run_scan(
    *,
    manifest_path: Path,
    corpus_dir: Path,
    output_path: Path,
    arm: str,
    engine_revision: str,
    engine_root: Path,
    dependency_lock_path: Path,
    expected_manifest_digest: str,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    scan_fn=isolated_scan,
) -> dict[str, Any]:
    entries = load_manifest(manifest_path)
    digest = manifest_digest(entries)
    if digest != expected_manifest_digest.lower():
        raise ValueError("manifest digest does not match the sealed digest")
    validate_corpus(entries, corpus_dir)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}", arm):
        raise ValueError("arm name is unsafe")

    records = []
    for entry in entries:
        input_path, _, text = read_corpus_item(corpus_dir, entry)
        raw = scan_fn(input_path, entry["declared_type"], engine_root, timeout_seconds)
        if not isinstance(raw, dict):
            raw = {"__runner_error__": "invalid_scan_output"}
        records.append(scan_record(entry, arm, raw, text))

    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite existing result file: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_path, records)
    runner_bytes = Path(__file__).resolve().read_bytes()
    dependency_lock_bytes = dependency_lock_path.read_bytes()
    metadata = {
        "arm": arm,
        "dependency_lock_sha256": sha256_bytes(dependency_lock_bytes),
        "engine_revision": engine_revision,
        "item_count": len(records),
        "manifest_digest": digest,
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "result_sha256": sha256_bytes(output_path.read_bytes()),
        "runner_sha256": sha256_bytes(runner_bytes),
        "unscored_items": sum(1 for record in records if record["error_state"] is not None),
    }
    metadata_path = output_path.with_suffix(output_path.suffix + ".metadata.json")
    metadata_path.write_text(
        json.dumps(metadata, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="",
    )
    return metadata


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)

    digest = subcommands.add_parser("digest-manifest")
    digest.add_argument("--manifest", type=Path, required=True)

    validate = subcommands.add_parser("validate-manifest")
    validate.add_argument("--manifest", type=Path, required=True)
    validate.add_argument("--corpus-dir", type=Path)

    scan = subcommands.add_parser("scan-arm")
    scan.add_argument("--manifest", type=Path, required=True)
    scan.add_argument("--corpus-dir", type=Path, required=True)
    scan.add_argument("--output", type=Path, required=True)
    scan.add_argument("--arm", required=True)
    scan.add_argument("--engine-revision", required=True)
    scan.add_argument("--engine-root", type=Path, required=True)
    scan.add_argument("--dependency-lock", type=Path, required=True)
    scan.add_argument("--expected-manifest-digest", required=True)
    scan.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)

    controls = subcommands.add_parser("scan-controls")
    controls.add_argument("--control-corpus", type=Path, required=True)
    controls.add_argument("--output", type=Path, required=True)
    controls.add_argument("--engine-revision", required=True)
    controls.add_argument("--control-arm", default="C2")
    controls.add_argument("--engine-root", type=Path, required=True)
    controls.add_argument("--dependency-lock", type=Path, required=True)
    controls.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)

    one = subcommands.add_parser("scan-one")
    one.add_argument("--input", type=Path, required=True)
    one.add_argument("--declared-type", required=True)
    one.add_argument("--engine-root", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "digest-manifest":
            entries = load_manifest(args.manifest)
            print(manifest_digest(entries))
            return 0
        if args.command == "validate-manifest":
            entries = load_manifest(args.manifest)
            if args.corpus_dir is not None:
                validate_corpus(entries, args.corpus_dir)
            print(
                json.dumps(
                    {
                        "item_count": len(entries),
                        "manifest_digest": manifest_digest(entries),
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "scan-arm":
            metadata = run_scan(
                manifest_path=args.manifest,
                corpus_dir=args.corpus_dir,
                output_path=args.output,
                arm=args.arm,
                engine_revision=args.engine_revision,
                engine_root=args.engine_root,
                dependency_lock_path=args.dependency_lock,
                expected_manifest_digest=args.expected_manifest_digest,
                timeout_seconds=args.timeout_seconds,
            )
            print(json.dumps(metadata, sort_keys=True))
            return 0
        if args.command == "scan-controls":
            result = run_control_scan(
                control_corpus_path=args.control_corpus,
                output_path=args.output,
                engine_revision=args.engine_revision,
                engine_root=args.engine_root,
                dependency_lock_path=args.dependency_lock,
                control_arm=args.control_arm,
                timeout_seconds=args.timeout_seconds,
            )
            print(json.dumps(result, sort_keys=True))
            return 0
        if args.command == "scan-one":
            result = scan_one(args.input, args.declared_type, args.engine_root)
            print(json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
            return 0
    except (OSError, ValueError, FileExistsError) as exc:
        print(f"protocol runner error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
