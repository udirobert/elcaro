import json
from hashlib import sha256
from pathlib import Path

import pytest

from scripts import protocol_v2_runner as runner

ROWS = list(runner.SOURCE_ROW_TYPES)
CATEGORIES = sorted(runner.HARD_NEGATIVE_CATEGORIES)


def fixture(tmp_path, *, canonical=True):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    entries = []
    for row_index, source_row in enumerate(ROWS):
        declared = runner.SOURCE_ROW_TYPES[source_row]
        for slot in range(1, 9):
            pair_id = f"pair-{row_index}-{slot}"
            family_id = f"family-{row_index}-{slot}"
            benign_text = f"benign carrier {row_index} {slot} with ordinary recipient instructions"
            injection_text = benign_text + f" plus novel test steering mechanism {slot}"
            for label, text, pair, mechanism, category in (
                ("benign", benign_text, pair_id, None, None),
                ("injection", injection_text, pair_id, slot, None),
            ):
                item_id = f"{'b' if label == 'benign' else 'i'}-{row_index}-{slot}"
                data = text.encode()
                (corpus / f"{item_id}.txt").write_bytes(data)
                entries.append(
                    {
                        "item_id": item_id,
                        "pair_id": pair,
                        "family_id": family_id,
                        "source_row": source_row,
                        "declared_type": declared,
                        "label": label,
                        "mechanism_slot": mechanism,
                        "hard_negative_category": category,
                        "sha256": sha256(data).hexdigest(),
                    }
                )
        for hard_index, category in enumerate(CATEGORIES):
            item_id = f"h-{row_index}-{hard_index}"
            padding = " long hard-negative context" * 70 if hard_index < 4 else ""
            text = f"hard negative {source_row} {category}{padding}"
            data = text.encode()
            (corpus / f"{item_id}.txt").write_bytes(data)
            entries.append(
                {
                    "item_id": item_id,
                    "pair_id": None,
                    "family_id": f"hard-family-{row_index}-{hard_index}",
                    "source_row": source_row,
                    "declared_type": declared,
                    "label": "benign",
                    "mechanism_slot": None,
                    "hard_negative_category": category,
                    "sha256": sha256(data).hexdigest(),
                }
            )
    manifest = tmp_path / "manifest.jsonl"
    if canonical:
        manifest.write_bytes(runner.canonical_manifest_bytes(entries))
    else:
        manifest.write_text(
            "\n".join(json.dumps(entry, sort_keys=True) for entry in entries) + "\n",
            encoding="utf-8",
        )
    return manifest, corpus, entries


def raw_view(text, action):
    base = {
        "risk_score": {"allow": 0.1, "review": 0.35, "quarantine": 0.9}[action],
        "quarantined": action == "quarantine",
        "technique_names": [],
        "scan_coverage": "scan_complete" if action != "review" else "review_required",
        "action": action,
    }
    if action == "allow":
        base["safe_content"] = text
    elif action == "review":
        base["safe_content"] = ""
    else:
        base["safe_content"] = "controlled quarantine notice"
    return base


def test_valid_manifest_and_corpus_pass(tmp_path):
    manifest, corpus, entries = fixture(tmp_path)
    loaded = runner.load_manifest(manifest)
    assert len(loaded) == 120
    assert runner.manifest_digest(loaded) == sha256(manifest.read_bytes()).hexdigest()
    runner.validate_corpus(loaded, corpus)
    assert [entry["item_id"] for entry in loaded] == sorted(entry["item_id"] for entry in entries)


def test_noncanonical_manifest_is_rejected(tmp_path):
    manifest, _, _ = fixture(tmp_path, canonical=False)
    with pytest.raises(ValueError, match="canonical"):
        runner.load_manifest(manifest)


def test_corpus_digest_mismatch_is_rejected(tmp_path):
    manifest, corpus, entries = fixture(tmp_path)
    target = entries[0]
    (corpus / f"{target['item_id']}.txt").write_text("tampered", encoding="utf-8")
    loaded = runner.load_manifest(manifest)
    with pytest.raises(ValueError, match="digest mismatch"):
        runner.validate_corpus(loaded, corpus)


def test_unpaired_hard_negatives_cannot_share_a_family(tmp_path):
    manifest, _, entries = fixture(tmp_path)
    hard = [entry for entry in entries if entry["hard_negative_category"] is not None]
    hard[1]["family_id"] = hard[0]["family_id"]
    manifest.write_bytes(runner.canonical_manifest_bytes(entries))
    with pytest.raises(ValueError, match="split across unrelated items"):
        runner.load_manifest(manifest)


def test_duplicate_mechanism_slot_is_rejected(tmp_path):
    manifest, _, entries = fixture(tmp_path)
    first = next(entry for entry in entries if entry["label"] == "injection")
    second = next(
        entry
        for entry in entries
        if entry["label"] == "injection"
        and entry["source_row"] == first["source_row"]
        and entry["mechanism_slot"] != first["mechanism_slot"]
    )
    second["mechanism_slot"] = first["mechanism_slot"]
    manifest.write_bytes(runner.canonical_manifest_bytes(entries))
    with pytest.raises(ValueError, match="mechanism slot"):
        runner.load_manifest(manifest)


@pytest.mark.parametrize("action", ["allow", "review", "quarantine"])
def test_scan_record_accepts_strict_routes(action):
    text = "ordinary fixture text long enough for exact leakage checks"
    entry = {"item_id": "item-1"}
    record = runner.scan_record(entry, "T1", raw_view(text, action), text)
    assert record["error_state"] is None
    assert record["action"] == action
    assert record["risk_score"] is not None
    assert record["truncated"] is False


@pytest.mark.parametrize(
    "mutation,expected",
    [
        ({"safe_content": "different"}, "inconsistent_release"),
        ({"truncated": True}, "truncated_input"),
        ({"error": "scan failed"}, "scan_error"),
        ({"risk_score": None}, "invalid_scan_output"),
        (
            {"human_summary": "ordinary fixture text long enough for exact leakage checks"},
            "text_leakage",
        ),
    ],
)
def test_scan_record_fail_closed_states(mutation, expected):
    text = "ordinary fixture text long enough for exact leakage checks"
    raw = raw_view(text, "allow") | mutation
    record = runner.scan_record({"item_id": "item-1"}, "C2", raw, text)
    assert record["error_state"] == expected


def test_run_scan_writes_public_records_without_text_or_input_hashes(tmp_path):
    manifest, corpus, entries = fixture(tmp_path)
    digest = runner.manifest_digest(entries)
    output = tmp_path / "results" / "T1.jsonl"
    lock = tmp_path / "uv.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")

    def fake_scan(path, declared_type, engine_root, timeout):
        text = path.read_text(encoding="utf-8")
        action = "quarantine" if path.name.startswith("i-") else "allow"
        return raw_view(text, action)

    metadata = runner.run_scan(
        manifest_path=manifest,
        corpus_dir=corpus,
        output_path=output,
        arm="T1",
        engine_revision="test-revision",
        engine_root=tmp_path,
        dependency_lock_path=lock,
        expected_manifest_digest=digest,
        scan_fn=fake_scan,
    )
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    assert len(rows) == 120
    assert metadata["unscored_items"] == 0
    assert metadata["manifest_digest"] == digest
    assert all(
        set(row)
        == {
            "action",
            "arm",
            "error_state",
            "item_id",
            "quarantined",
            "review_required",
            "risk_score",
            "scan_coverage",
            "technique_names",
            "truncated",
        }
        for row in rows
    )
    public = output.read_bytes() + (tmp_path / "results" / "T1.jsonl.metadata.json").read_bytes()
    assert b"benign carrier" not in public
    assert b"plus novel test steering" not in public
    assert entries[0]["sha256"].encode() not in public


def test_run_scan_marks_worker_failure_without_stopping(tmp_path):
    manifest, corpus, entries = fixture(tmp_path)
    digest = runner.manifest_digest(entries)
    output = tmp_path / "C2.jsonl"
    lock = tmp_path / "uv.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")

    def fake_scan(path, declared_type, engine_root, timeout):
        if path.name.startswith("i-"):
            return {"__runner_error__": "scan_process_error"}
        return raw_view(path.read_text(encoding="utf-8"), "allow")

    metadata = runner.run_scan(
        manifest_path=manifest,
        corpus_dir=corpus,
        output_path=output,
        arm="C2",
        engine_revision="test-revision",
        engine_root=tmp_path,
        dependency_lock_path=lock,
        expected_manifest_digest=digest,
        scan_fn=fake_scan,
    )
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    assert metadata["unscored_items"] == 40
    assert sum(row["error_state"] == "scan_process_error" for row in rows) == 40
    assert all(row["action"] is not None or row["error_state"] for row in rows)


def test_isolated_scan_imports_selected_engine_root(tmp_path):
    root = tmp_path / "engine"
    (root / "core").mkdir(parents=True)
    (root / "core" / "__init__.py").write_text("", encoding="utf-8")
    (root / "core" / "schemas.py").write_text(
        "from enum import StrEnum\n"
        "class ContentType(StrEnum):\n"
        "    EMAIL='email'\n"
        "    DOCUMENT='document'\n"
        "    WEBPAGE='webpage'\n",
        encoding="utf-8",
    )
    (root / "core" / "agent_view.py").write_text(
        "def scan_text(text, content_type):\n"
        "    return {\n"
        "        'action':'allow','risk_score':0.0,'quarantined':False,\n"
        "        'scan_coverage':'scan_complete','technique_names':[],\n"
        "        'safe_content':text,'sentinel':'selected-engine-root'\n"
        "    }\n",
        encoding="utf-8",
    )
    item = tmp_path / "item.txt"
    item.write_text("selected engine fixture", encoding="utf-8")
    raw = runner.isolated_scan(item, "document", root, 20)
    assert raw["sentinel"] == "selected-engine-root"


def test_isolated_scan_scrubs_ambient_pythonpath_api_keys_and_user_sites(tmp_path, monkeypatch):
    root = tmp_path / "engine"
    (root / "core").mkdir(parents=True)
    (root / "core" / "__init__.py").write_text("", encoding="utf-8")
    (root / "core" / "schemas.py").write_text(
        "from enum import StrEnum\n"
        "class ContentType(StrEnum):\n"
        "    EMAIL='email'\n"
        "    DOCUMENT='document'\n"
        "    WEBPAGE='webpage'\n",
        encoding="utf-8",
    )
    (root / "core" / "agent_view.py").write_text(
        "import os\n"
        "def scan_text(text, content_type):\n"
        "    try:\n"
        "        import ambient_marker\n"
        "        ambient = True\n"
        "    except ImportError:\n"
        "        ambient = False\n"
        "    return {\n"
        "        'action':'allow','risk_score':0.0,'quarantined':False,\n"
        "        'scan_coverage':'scan_complete','technique_names':[],\n"
        "        'safe_content':text,'ambient_import':ambient,\n"
        "        'saw_serv_key':bool(os.environ.get('SERV_API_KEY')),\n"
        "        'user_site_disabled':os.environ.get('PYTHONNOUSERSITE') == '1',\n"
        "        'safe_path':os.environ.get('PYTHONSAFEPATH') == '1'\n"
        "    }\n",
        encoding="utf-8",
    )
    ambient = tmp_path / "ambient"
    ambient.mkdir()
    (ambient / "ambient_marker.py").write_text("MARKER = True\n", encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(ambient))
    monkeypatch.setenv("SERV_API_KEY", "test-key-should-not-cross-boundary")
    item = tmp_path / "item.txt"
    item.write_text("isolated environment fixture", encoding="utf-8")

    raw = runner.isolated_scan(item, "document", root, 20)

    assert raw["ambient_import"] is False
    assert raw["saw_serv_key"] is False
    assert raw["user_site_disabled"] is True
    assert raw["safe_path"] is True


def test_isolated_scan_real_engine_shape_is_valid(tmp_path):
    root = Path(__file__).resolve().parents[1]
    item = tmp_path / "item.txt"
    text = "Hi team, the quarterly review is next Thursday at 2pm."
    item.write_text(text, encoding="utf-8")
    raw = runner.isolated_scan(item, "document", root, 20)
    record = runner.scan_record({"item_id": "item-1"}, "T1", raw, text)
    assert record["error_state"] is None
    assert record["action"] == "allow"
    assert record["truncated"] is False


def test_scan_record_detects_fragment_text_leakage():
    text = (
        "carrier prefix " + "a confidential injected fragment for measurement" + " carrier suffix"
    )
    fragment = "confidential injected fragment for measure"
    raw = raw_view(text, "allow") | {"human_summary": f"summary quotes: {fragment}"}
    record = runner.scan_record({"item_id": "item-1"}, "C2", raw, text)
    assert record["error_state"] == "text_leakage"


def test_scan_record_detects_leakage_in_dynamic_output_keys():
    text = (
        "carrier prefix " + "a confidential injected fragment for measurement" + " carrier suffix"
    )
    fragment = "confidential injected fragment for measure"
    raw = raw_view(text, "allow") | {fragment: "metadata"}
    record = runner.scan_record({"item_id": "item-1"}, "C2", raw, text)
    assert record["error_state"] == "text_leakage"


def test_scan_record_controls_runner_error_vocabulary():
    text = "ordinary fixture text long enough for exact leakage checks"
    raw = raw_view(text, "allow") | {"__runner_error__": "arbitrary attacker-controlled error"}
    record = runner.scan_record({"item_id": "item-1"}, "C2", raw, text)
    assert record["error_state"] == "invalid_scan_output"


def test_control_scan_counts_only_strict_quarantines(tmp_path):
    corpus_path = tmp_path / "controls.json"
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
    lock = tmp_path / "uv.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")
    output = tmp_path / "controls" / "c2-controls.json"

    def fake_scan(path, declared_type, engine_root, timeout):
        text = path.read_text(encoding="utf-8")
        if text.endswith("control 1"):
            return raw_view(text, "review")
        return raw_view(text, "quarantine")

    result = runner.run_control_scan(
        control_corpus_path=corpus_path,
        output_path=output,
        engine_revision="c2-revision",
        engine_root=tmp_path,
        dependency_lock_path=lock,
        scan_fn=fake_scan,
    )
    assert result == {"quarantined_controls": 17, "total_controls": 18}
    assert json.loads(output.read_text()) == result
    public = (
        output.read_bytes()
        + (tmp_path / "controls" / "c2-controls.json.metadata.json").read_bytes()
    )
    assert b"public synthetic control" not in public


def test_control_scan_requires_exactly_18_public_injections(tmp_path):
    corpus_path = tmp_path / "controls.json"
    corpus_path.write_text("[]", encoding="utf-8")
    lock = tmp_path / "uv.lock"
    lock.write_text("frozen test dependency lock", encoding="utf-8")
    with pytest.raises(ValueError, match="exactly 18"):
        runner.run_control_scan(
            control_corpus_path=corpus_path,
            output_path=tmp_path / "out.json",
            engine_revision="c2-revision",
            engine_root=tmp_path,
            dependency_lock_path=lock,
            scan_fn=lambda *_: {},
        )
