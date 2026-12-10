from __future__ import annotations

import json
from pathlib import Path

import pytest

from swarm.autopsy import build_pack
from swarm.bench_autopsy import _score, _selection_recall, generate


@pytest.fixture()
def bench(tmp_path: Path):
    corpus = tmp_path / "corpus"
    generate(corpus, pages=4, revisions_per_page=3)
    pack = build_pack(
        corpus,
        start="2026-06-16",
        end="2026-06-22",
        mode="window",
        excludes=(),
        out_dir=tmp_path / "run",
    )
    expected = json.loads((corpus / "expected.json").read_text())
    id_map = {r.original_id: r.rid for r in pack.records}
    return corpus, pack, expected, id_map


def test_generate_is_deterministic(tmp_path: Path) -> None:
    generate(tmp_path / "a", pages=2, revisions_per_page=2)
    generate(tmp_path / "b", pages=2, revisions_per_page=2)
    for name in ("revisions.jsonl", "records.jsonl", "pages.jsonl", "expected.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_score_counts_coverage_and_decoy_false_positive(bench) -> None:
    _, pack, expected, id_map = bench
    inc_a = [id_map[x] for x in expected["incidents"][0]["record_ids"]]
    dec2 = [id_map[x] for x in expected["decoys"][1]["record_ids"][:2]]
    case = {
        "hypotheses": [
            {"id": "H1", "status": "validated", "record_ids": inc_a},
            {"id": "H2", "status": "validated", "record_ids": dec2},
            {"id": "H3", "status": "rejected", "record_ids": inc_a},
        ]
    }
    scored = _score(case, pack, expected)
    assert scored["savant_recall"] == 0.25
    assert scored["counts"]["covered"] == 1
    assert scored["counts"]["false_negatives"] == 3
    assert scored["counts"]["false_positives_decoy"] == 1
    assert scored["precision"] == 0.5


def test_score_marks_structural_incident_non_novel(bench) -> None:
    _, pack, expected, _ = bench
    scored = _score({"hypotheses": []}, pack, expected)
    rows = {row["id"]: row for row in scored["incidents"]}
    assert rows["INC-C"]["provenance_visible"] and rows["INC-C"]["lexical_visible"]
    assert not rows["INC-A"]["provenance_visible"]
    assert not rows["INC-A"]["per_message_visible"]


def test_selection_drops_quiet_incident_pages(bench) -> None:
    corpus, _, expected, _ = bench
    rows = {row["id"]: row for row in _selection_recall(corpus, expected["incidents"])}
    assert rows["INC-C"]["recall"] == 1.0
    assert rows["INC-A"]["recall"] < 1.0
