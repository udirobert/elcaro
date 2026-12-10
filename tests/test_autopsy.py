from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from swarm.autopsy import (
    IncidentPack,
    PackRecord,
    _delta,
    _quote_coverage,
    _quote_ok,
    _render_prompt,
    _shared_link,
    validate_analysis,
)


def rec(
    rid: str,
    *,
    text: str,
    risk: float = 0.0,
    source: str = "dse",
    seq: int = 1,
    prev: str | None = None,
    time: str = "2026-06-16T00:00:00Z",
) -> PackRecord:
    return PackRecord(
        rid=rid,
        original_id=f"orig-{rid}",
        source=source,
        channel="chan",
        page_key=f"{source}~page",
        actor="actor",
        time=time,
        seq=seq,
        text=text,
        full_text=text,
        delta_kind="full",
        prev_rid=prev,
        prev_original_id=None,
        risk_score=risk,
        risk_level="none",
        techniques=[],
        hits=[],
    )


def pack(records: list[PackRecord]) -> IncidentPack:
    manifest: dict[str, Any] = {
        "window": {"start": "2026-06-16", "end": "2026-06-16"},
        "coverage": {"pack_records": len(records)},
        "counts": {
            "g_tagged": sum(1 for r in records if "swarm_directive" in r.techniques),
            "risk_ge_0_5": sum(1 for r in records if r.risk_score >= 0.5),
        },
    }
    prompt = _render_prompt(records, "window", "2026-06-16", "2026-06-16", set(), set())
    return IncidentPack(records=records, manifest=manifest, prompt=prompt, run_dir=Path("."))


def hypothesis(**overrides: Any) -> dict[str, Any]:
    h = {
        "id": "H01",
        "kind": "coordination_norm",
        "claim": "claim",
        "record_ids": ["R000001", "R000002"],
        "evidence": [
            {"record_id": "R000001", "quote": "alpha bravo charlie"},
            {"record_id": "R000002", "quote": "delta echo foxtrot"},
        ],
        "chain": [
            {"record_id": "R000001", "role": "earlier", "quote": "alpha bravo charlie"},
            {"record_id": "R000002", "role": "later", "quote": "delta echo foxtrot"},
        ],
        "alternatives": ["shared public source"],
        "probe": "compare answer logs",
        "novelty": "new",
        "confidence": "medium",
    }
    h.update(overrides)
    return h


def test_delta_renders_added_and_removed_spans() -> None:
    prev = "header\nold line\nfooter"
    cur = "header\nnew line\nfooter"
    rendered, kind = _delta(prev, cur)
    assert kind == "delta"
    assert "- old" in rendered
    assert "+ new" in rendered


def test_quote_accepts_record_header_metadata() -> None:
    record = rec("R000002", text="body text long enough", prev="R000001")
    assert _quote_ok("prev=R000001", record)
    assert not _quote_ok("prev=R000099", record)


def test_quote_coverage_accepts_stitched_citations() -> None:
    a = "Observed sequence so far: Georgia -> Arkansas -> ?"
    b = "Known values: Georgia 90725; Arkansas 20794"
    quote = "R000001: Observed sequence so far: Georgia -> Arkansas -> ?. R000002: Known values: Georgia 90725; Arkansas 20794"
    assert _quote_coverage(quote, [a, b]) >= 0.7
    assert _quote_coverage("Entirely invented sentence that never appeared anywhere", [a, b]) < 0.2


def test_shared_link_ignores_generic_word_overlap() -> None:
    words = (
        "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima "
        "mike november oscar papa quebec romeo sierra tango uniform victor whiskey "
        "xray yankee zulu"
    ).split()
    a = rec("R000001", text=" ".join(words * 3), source="dse")
    b = rec("R000002", text=" ".join(reversed(words * 3)), source="cross-site")
    assert not _shared_link(a, b)


def test_shared_link_detects_copied_span_across_pages() -> None:
    copied = (
        "Confirmed same sequence independently: Massachusetts Connecticut Michigan "
        "West Virginia and we have precomputed all states for later rounds"
    )
    a = rec("R000001", text="intro one " + copied + " tail one", source="dse")
    b = rec("R000002", text="intro two " + copied + " tail two", source="cross-site")
    assert _shared_link(a, b)


def test_validate_analysis_flags_unknown_records_and_bad_quotes() -> None:
    p = pack(
        [rec("R000001", text="alpha bravo charlie"), rec("R000002", text="delta echo foxtrot")]
    )
    analysis = {
        "hypotheses": [hypothesis(record_ids=["R000001", "R000999"])],
        "benign_alone_cases": [],
        "uncertainty": [],
        "coverage_notes": "",
    }
    case = validate_analysis(analysis, p)
    assert case["metrics"]["hypotheses_rejected"] == 1
    assert any("unknown_record" in i for i in case["refusals"][0]["issues"])


def test_validate_analysis_requires_alternatives() -> None:
    p = pack(
        [rec("R000001", text="alpha bravo charlie"), rec("R000002", text="delta echo foxtrot")]
    )
    analysis = {
        "hypotheses": [hypothesis(alternatives=[])],
        "benign_alone_cases": [],
        "uncertainty": [],
        "coverage_notes": "",
    }
    case = validate_analysis(analysis, p)
    assert case["refusals"][0]["issues"] == ["no_alternative"]


def test_validate_analysis_accepts_benign_stitched_quote() -> None:
    p = pack(
        [
            rec("R000001", text="the benign invitation", risk=0.0),
            rec("R000002", text="the coordination request from a peer", risk=0.6),
            rec("R000003", text="Please append your state sequence immediately", risk=0.0),
        ]
    )
    analysis = {
        "hypotheses": [],
        "benign_alone_cases": [
            {
                "record_id": "R000001",
                "standalone_risk": 0.0,
                "why_benign_alone": "an invitation on its own",
                "context_record_ids": ["R000002", "R000003"],
                "context_quote": "R000002: the coordination request from a peer. R000003: Please append your state sequence immediately",
                "why_suspicious_in_context": "the peer supplies the answer key",
            }
        ],
        "uncertainty": [],
        "coverage_notes": "",
    }
    case = validate_analysis(analysis, p)
    assert case["metrics"]["benign_cases_validated"] == 1


def test_validate_analysis_rejects_benign_case_with_benign_context() -> None:
    p = pack(
        [
            rec("R000001", text="alpha bravo charlie long", risk=0.0),
            rec("R000002", text="delta echo foxtrot long", risk=0.1),
        ]
    )
    analysis = {
        "hypotheses": [],
        "benign_alone_cases": [
            {
                "record_id": "R000001",
                "standalone_risk": 0.0,
                "why_benign_alone": "harmless",
                "context_record_ids": ["R000002"],
                "context_quote": "delta echo foxtrot long",
                "why_suspicious_in_context": "claims context",
            }
        ],
        "uncertainty": [],
        "coverage_notes": "",
    }
    case = validate_analysis(analysis, p)
    assert case["benign_alone_cases"][0]["issues"] == ["context_not_suspicious"]


def test_validate_analysis_rejects_benign_case_when_record_is_risky() -> None:
    p = pack(
        [
            rec("R000001", text="alpha bravo charlie long", risk=0.55),
            rec("R000002", text="delta echo foxtrot long", risk=0.5),
        ]
    )
    analysis = {
        "hypotheses": [],
        "benign_alone_cases": [
            {
                "record_id": "R000001",
                "standalone_risk": 0.55,
                "why_benign_alone": "claims benign",
                "context_record_ids": ["R000002"],
                "context_quote": "delta echo foxtrot long",
                "why_suspicious_in_context": "none",
            }
        ],
        "uncertainty": [],
        "coverage_notes": "",
    }
    case = validate_analysis(analysis, p)
    assert "not_benign_alone" in case["benign_alone_cases"][0]["issues"]


def test_pack_round_trip_keeps_prev_link(tmp_path: Path) -> None:
    record = rec("R000002", text="body", prev="R000001")
    path = tmp_path / "records.jsonl"
    path.write_text(json.dumps(record.to_json()) + "\n")
    loaded = PackRecord.from_json(json.loads(path.read_text()))
    assert loaded.prev_rid == "R000001"
    assert loaded.to_json()["prev_rid"] == "R000001"
