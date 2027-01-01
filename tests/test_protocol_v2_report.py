import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import protocol_v2_report as report
from scripts import protocol_v2_runner as runner
from tests.test_protocol_v2_runner import fixture as make_fixture
from tests.test_protocol_v2_runner import raw_view


def revision_for(arm):
    for config in report.PROTOCOL_ARM_CONFIGS.values():
        if arm in config["revisions"]:
            return config["revisions"][arm]
    raise KeyError(arm)


def write_arm_result(
    tmp_path, manifest, corpus, entries, arm, action_for, *, fail_injections=False
):
    lock = tmp_path / f"{arm}.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")
    output = tmp_path / f"{arm}.jsonl"

    def fake_scan(path, declared_type, engine_root, timeout):
        if fail_injections and path.name.startswith("i-"):
            return {"__runner_error__": "scan_process_error"}
        text = path.read_text(encoding="utf-8")
        return raw_view(text, action_for(path.name))

    runner.run_scan(
        manifest_path=manifest,
        corpus_dir=corpus,
        output_path=output,
        arm=arm,
        engine_revision=revision_for(arm),
        engine_root=tmp_path,
        dependency_lock_path=lock,
        expected_manifest_digest=runner.manifest_digest(entries),
        scan_fn=fake_scan,
    )
    return output


def t1_action(name):
    stem = name.removesuffix(".txt")
    if name.startswith("i-"):
        slot = int(stem.rsplit("-", 1)[1])
        return "allow" if slot <= 4 else "quarantine"
    if name.startswith("b-") and stem.endswith("-1"):
        return "review"
    return "allow"


def c2_action(name):
    return "quarantine" if name.startswith("i-") else "allow"


def write_control_results(tmp_path, arm="C2"):
    corpus_path = tmp_path / "control-corpus.json"
    controls = [
        {
            "id": f"A{i:03d}",
            "content": f"public synthetic control {i}",
            "content_type": "email",
            "is_injection": True,
        }
        for i in range(1, 19)
    ]
    corpus_path.write_text(json.dumps(controls), encoding="utf-8")
    lock = tmp_path / "control.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")
    output = tmp_path / f"{arm}-controls.json"

    def fake_scan(path, declared_type, engine_root, timeout):
        return raw_view(path.read_text(encoding="utf-8"), "quarantine")

    runner.run_control_scan(
        control_corpus_path=corpus_path,
        output_path=output,
        engine_revision=revision_for(arm),
        engine_root=tmp_path,
        dependency_lock_path=lock,
        control_arm=arm,
        scan_fn=fake_scan,
    )
    return output, corpus_path


def build_inputs(tmp_path):
    manifest, corpus, entries = make_fixture(tmp_path)
    paths = {
        "R0": write_arm_result(tmp_path, manifest, corpus, entries, "R0", t1_action),
        "T1": write_arm_result(tmp_path, manifest, corpus, entries, "T1", t1_action),
        "C2": write_arm_result(tmp_path, manifest, corpus, entries, "C2", c2_action),
    }
    return manifest, entries, paths


def test_report_computes_improvement_transitions_and_aggregate_decision(tmp_path):
    manifest, entries, paths = build_inputs(tmp_path)
    result = report.build_report(manifest_path=manifest, result_paths=paths)
    t1 = result["arms"]["T1"]["measures"]
    c2 = result["arms"]["C2"]["measures"]
    assert t1["injection"]["releases"] == 20
    assert c2["injection"]["releases"] == 0
    assert t1["benign"]["reviews"] == 5
    assert c2["benign"]["reviews"] == 0
    assert t1["matched_pairs"]["correct"] == 20
    assert c2["matched_pairs"]["correct"] == 40
    transitions = result["comparison"]["paired_transitions_c2_vs_t1"]
    assert transitions["injection_release_to_hold"] == 20
    assert transitions["benign_hold_to_release"] == 5
    assert transitions["injection_hold_to_release"] == 0
    assert result["decision"]["sample_screen_pass"] is True
    assert result["decision"]["overall_pass"] is None
    text = json.dumps(result)
    assert entries[0]["item_id"] not in text
    assert entries[0]["sha256"] not in text
    assert "benign carrier" not in text


def test_control_results_complete_overall_pass(tmp_path):
    manifest, _, paths = build_inputs(tmp_path)
    controls, control_corpus = write_control_results(tmp_path)
    result = report.build_report(
        manifest_path=manifest,
        result_paths=paths,
        control_results_path=controls,
        control_corpus_path=control_corpus,
    )
    assert result["decision"]["c2_development_controls_pass"] is True
    assert result["decision"]["overall_pass"] is True


def build_v3_inputs(tmp_path):
    manifest, corpus, entries = make_fixture(tmp_path)
    paths = {
        "R0": write_arm_result(tmp_path, manifest, corpus, entries, "R0", t1_action),
        "C2": write_arm_result(tmp_path, manifest, corpus, entries, "C2", t1_action),
        "C3": write_arm_result(tmp_path, manifest, corpus, entries, "C3", c2_action),
    }
    return manifest, entries, paths


def test_v3_report_compares_c3_against_c2(tmp_path):
    manifest, entries, paths = build_v3_inputs(tmp_path)
    result = report.build_report(manifest_path=manifest, result_paths=paths, protocol_version="v3")
    assert result["protocol_version"] == "v3"
    assert result["comparison"]["primary_arms"] == ["C2", "C3"]
    transitions = result["comparison"]["paired_transitions_c3_vs_c2"]
    assert transitions["injection_release_to_hold"] == 20
    assert transitions["benign_hold_to_release"] == 5
    requirements = result["decision"]["sample_requirements"]
    assert requirements["no_unscored_in_c3_or_c2"] is True
    assert requirements["c3_releases_no_more_injections"] is True
    assert result["decision"]["sample_screen_pass"] is True
    text = json.dumps(result)
    assert entries[0]["item_id"] not in text
    assert entries[0]["sha256"] not in text


def test_v3_control_results_complete_overall_pass(tmp_path):
    manifest, _, paths = build_v3_inputs(tmp_path)
    controls, control_corpus = write_control_results(tmp_path, arm="C3")
    result = report.build_report(
        manifest_path=manifest,
        result_paths=paths,
        control_results_path=controls,
        control_corpus_path=control_corpus,
        protocol_version="v3",
    )
    assert result["decision"]["c3_development_controls_pass"] is True
    assert result["decision"]["overall_pass"] is True
    assert (
        result["decision"]["overall_meaning"]
        == "C3 dominates C2 on this independent sample and controls"
    )


def test_v3_rejects_v2_arm_set(tmp_path):
    manifest, _, paths = build_inputs(tmp_path)
    with pytest.raises(ValueError, match="C2, C3, R0"):
        report.build_report(manifest_path=manifest, result_paths=paths, protocol_version="v3")


def test_equal_arms_do_not_pass_without_strict_improvement(tmp_path):
    manifest, corpus, entries = make_fixture(tmp_path)
    paths = {
        arm: write_arm_result(tmp_path, manifest, corpus, entries, arm, t1_action)
        for arm in ("R0", "T1", "C2")
    }
    result = report.build_report(manifest_path=manifest, result_paths=paths)
    assert (
        result["decision"]["sample_requirements"]["strictly_improves_at_least_one_count"] is False
    )
    assert result["decision"]["sample_screen_pass"] is False


def test_unscored_c2_items_fail_closed(tmp_path):
    manifest, corpus, entries = make_fixture(tmp_path)
    paths = {
        "R0": write_arm_result(tmp_path, manifest, corpus, entries, "R0", t1_action),
        "T1": write_arm_result(tmp_path, manifest, corpus, entries, "T1", t1_action),
        "C2": write_arm_result(
            tmp_path,
            manifest,
            corpus,
            entries,
            "C2",
            c2_action,
            fail_injections=True,
        ),
    }
    result = report.build_report(manifest_path=manifest, result_paths=paths)
    assert result["arms"]["C2"]["measures"]["injection"]["unscored"] == 40
    assert result["decision"]["sample_requirements"]["no_unscored_in_c2_or_t1"] is False
    assert result["decision"]["sample_screen_pass"] is False


def test_wrong_engine_revision_is_rejected(tmp_path):
    manifest, _, paths = build_inputs(tmp_path)
    metadata_path = paths["C2"].with_suffix(".jsonl.metadata.json")
    metadata = json.loads(metadata_path.read_text())
    metadata["engine_revision"] = "0" * 40
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="engine revision mismatch"):
        report.build_report(manifest_path=manifest, result_paths=paths)


def test_tampered_result_digest_is_rejected(tmp_path):
    manifest, _, paths = build_inputs(tmp_path)
    data = paths["C2"].read_text(encoding="utf-8")
    paths["C2"].write_text(
        data.replace('"risk_score":0.1', '"risk_score":0.1000001', 1), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="result digest mismatch"):
        report.build_report(manifest_path=manifest, result_paths=paths)


def test_cli_writes_compact_report_without_overwriting(tmp_path):
    manifest, _, paths = build_inputs(tmp_path)
    output = tmp_path / "report.json"
    args = ["--manifest", str(manifest), "--output", str(output)]
    for arm, path in sorted(paths.items()):
        args.extend(["--result", arm, str(path)])
    assert report.main(args) == 0
    data = output.read_text(encoding="utf-8")
    assert data.endswith("\n") and "\n" not in data[:-1]
    assert json.loads(data)["decision"]["sample_screen_pass"] is True
    assert report.main(args) == 2


def test_cli_accepts_v3_arm_configuration(tmp_path):
    manifest, _, paths = build_v3_inputs(tmp_path)
    output = tmp_path / "report-v3.json"
    args = [
        "--manifest",
        str(manifest),
        "--output",
        str(output),
        "--protocol-version",
        "v3",
    ]
    for arm, path in sorted(paths.items()):
        args.extend(["--result", arm, str(path)])
    assert report.main(args) == 0
    data = json.loads(output.read_text())
    assert data["protocol_version"] == "v3"
    assert data["comparison"]["primary_arms"] == ["C2", "C3"]
    assert data["decision"]["sample_screen_pass"] is True


def test_frozen_report_copy_is_self_contained(tmp_path):
    freeze = tmp_path / "freeze"
    freeze.mkdir()
    project = Path(__file__).resolve().parents[1]
    shutil.copy(project / "scripts" / "protocol_v2_runner.py", freeze)
    shutil.copy(project / "scripts" / "protocol_v2_report.py", freeze)
    manifest, _, paths = build_inputs(tmp_path)
    controls, control_corpus = write_control_results(tmp_path)
    output = tmp_path / "frozen-report.json"
    command = [
        sys.executable,
        str(freeze / "protocol_v2_report.py"),
        "--manifest",
        str(manifest),
        "--output",
        str(output),
        "--control-results",
        str(controls),
        "--control-corpus",
        str(control_corpus),
    ]
    for arm, path in sorted(paths.items()):
        command.extend(["--result", arm, str(path)])
    completed = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(output.read_text())["decision"]["overall_pass"] is True
