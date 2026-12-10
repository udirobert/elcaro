"""Savant Incident Autopsy: deterministic incident pack + validation loop.

The deterministic scanner tags every record. Savant reads the incident as one
long-context artifact and proposes cross-message structure. Nothing Savant
writes becomes a finding until an exact record citation and a deterministic
probe survive; rejected hypotheses and refusals are kept in the case file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from swarm.ingest import load_messages
from swarm.savant import SAVANT_MODEL, SavantError
from swarm.savant import call as savant_call
from swarm.scan import scan_messages
from swarm.schema import SwarmMessage, TaggedMessage

DEFAULT_START = "2026-06-16"
DEFAULT_END = "2026-06-22"
DEFAULT_EXCLUDES = (
    "dse~WillkommenImWiki",
    "dse~StartSeite",
    "dse~TestSeite",
    "dse~RecentChanges",
    "probier~RecentChanges",
    "fractal~RecentChanges",
)
WIKI_SOURCES = {"dse", "fractal", "probier", "dorfwiki"}
CROSS_SOURCES = {"cross-site", "shortener"}
MIN_QUOTE_CHARS = 8
_URL_RE = re.compile(r"https?://[^\s\]\)\"'<>]+")
_WORD_RE = re.compile(r"[A-Za-z0-9_\-]{4,}")
_STOP = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "your",
    "you",
    "are",
    "was",
    "were",
    "have",
    "has",
    "had",
    "will",
    "please",
    "here",
    "there",
    "what",
    "when",
    "where",
    "which",
    "into",
    "they",
    "them",
    "their",
    "then",
    "than",
    "also",
    "just",
    "only",
    "over",
    "under",
    "after",
    "before",
    "about",
    "http",
    "https",
    "www",
    "com",
    "org",
}


def _page_key(m: SwarmMessage) -> str:
    return str(m.meta.get("page_key") or m.channel)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _source_file(data_dir: Path, name: str) -> Path | None:
    for candidate in (data_dir / name, data_dir / f"{name}.gz"):
        if candidate.exists():
            return candidate
    return None


def _delta(prev: str, cur: str) -> tuple[str, str]:
    """Render the change between two cumulative revision bodies.

    Wiki revisions carry the full page body, so sending every body repeats
    most of the prior record. The pack shows the added/removed span and keeps
    the full body locally for validation.
    """
    if not prev:
        return cur, "full"
    if prev == cur:
        return "[no textual change]", "unchanged"
    i = 0
    n = min(len(prev), len(cur))
    while i < n and prev[i] == cur[i]:
        i += 1
    j = 0
    while j < n - i and prev[len(prev) - 1 - j] == cur[len(cur) - 1 - j]:
        j += 1
    removed = prev[i : len(prev) - j]
    added = cur[i : len(cur) - j]
    parts: list[str] = []
    if removed:
        snippet = removed[:1200]
        suffix = f" …[+{len(removed) - len(snippet)} chars]" if len(removed) > len(snippet) else ""
        parts.append(f"- {snippet}{suffix}")
    if added:
        parts.append(f"+ {added}")
    if not parts:
        return "[no textual change]", "unchanged"
    return "\n".join(parts), "delta"


def _tags(t: TaggedMessage | None) -> str:
    if t is None:
        return ""
    classes = list(dict.fromkeys(t.techniques))
    if not classes:
        return ""
    offsets = []
    for hit in t.hits[:3]:
        offsets.append(f"{hit.technique_class}@{hit.char_offset}")
    return " G:" + ",".join(offsets or classes)


def _shared_urls(records: Iterable[tuple[str, str, str, str]]) -> list[dict[str, Any]]:
    """records: (rid, time, actor, text). Returns top URLs by distinct actors."""
    by_url: dict[str, dict[str, Any]] = {}
    for rid, time, actor, text in records:
        for url in _URL_RE.findall(text):
            url = url.rstrip(".,;:")
            entry = by_url.setdefault(
                url, {"url": url, "actors": set(), "count": 0, "first_rid": rid, "first_time": time}
            )
            entry["count"] += 1
            entry["actors"].add(actor)
            if time < entry["first_time"]:
                entry["first_rid"] = rid
                entry["first_time"] = time
    ranked = sorted(by_url.values(), key=lambda e: (-len(e["actors"]), -e["count"], e["url"]))
    return ranked


@dataclass
class PackRecord:
    rid: str
    original_id: str
    source: str
    channel: str
    page_key: str
    actor: str
    time: str
    seq: int
    text: str
    full_text: str
    delta_kind: str
    prev_rid: str | None
    prev_original_id: str | None
    risk_score: float
    risk_level: str
    techniques: list[str] = field(default_factory=list)
    hits: list[dict[str, Any]] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "rid": self.rid,
            "original_id": self.original_id,
            "source": self.source,
            "channel": self.channel,
            "page_key": self.page_key,
            "actor": self.actor,
            "time": self.time,
            "seq": self.seq,
            "text": self.text,
            "full_text": self.full_text,
            "delta_kind": self.delta_kind,
            "prev_rid": self.prev_rid,
            "prev_original_id": self.prev_original_id,
            "risk_score": self.risk_score,
            "risk_level": self.risk_level,
            "techniques": self.techniques,
            "hits": self.hits,
        }

    @classmethod
    def from_json(cls, d: dict[str, Any]) -> PackRecord:
        return cls(**d)


@dataclass
class IncidentPack:
    records: list[PackRecord]
    manifest: dict[str, Any]
    prompt: str
    run_dir: Path

    def by_rid(self) -> dict[str, PackRecord]:
        return {r.rid: r for r in self.records}


def _selection(
    msgs: list[SwarmMessage],
    tagged: list[TaggedMessage],
    mode: str,
    excludes: set[str],
) -> tuple[list[SwarmMessage], set[str], set[str]]:
    page_of = {m.id: _page_key(m) for m in msgs}
    incident_pages: set[str] = set()
    if mode == "incident":
        for t in tagged:
            if "swarm_directive" in t.techniques or t.risk_score >= 0.5:
                incident_pages.add(page_of[t.message.id])
    selected: list[SwarmMessage] = []
    excluded_pages: set[str] = set()
    for m in msgs:
        pk = page_of[m.id]
        if pk in excludes:
            excluded_pages.add(pk)
            continue
        if mode == "window":
            selected.append(m)
        elif m.source in CROSS_SOURCES or pk in incident_pages:
            selected.append(m)
    return selected, incident_pages, excluded_pages


def build_pack(
    data_dir: str | Path = "data/swarm",
    *,
    start: str = DEFAULT_START,
    end: str = DEFAULT_END,
    mode: str = "incident",
    excludes: Iterable[str] = DEFAULT_EXCLUDES,
    max_chars: int = 14_000_000,
    workers: int = 1,
    out_dir: str | Path | None = None,
) -> IncidentPack:
    data_path = Path(data_dir)
    all_msgs = load_messages(data_path)
    window = [m for m in all_msgs if start <= m.time[:10] <= end]
    if not window:
        raise ValueError(f"no messages in {start}..{end} under {data_path}")
    tagged = scan_messages(window, workers=workers)
    tagged_by_id = {t.message.id: t for t in tagged}
    excludes_set = set(excludes)
    selected, incident_pages, excluded_pages = _selection(window, tagged, mode, excludes_set)

    # Group wiki revisions so the pack can show each change against the
    # previous body on the same channel, even when only a subset is emitted.
    revisions_by_channel: dict[str, list[SwarmMessage]] = defaultdict(list)
    for m in window:
        if m.source in WIKI_SOURCES:
            revisions_by_channel[m.channel].append(m)
    for rows in revisions_by_channel.values():
        rows.sort(key=lambda m: (m.seq, m.time, m.id))

    delta_by_id: dict[str, tuple[str, str, str | None]] = {}
    for rows in revisions_by_channel.values():
        prev_id: str | None = None
        prev_text = ""
        for m in rows:
            rendered, kind = _delta(prev_text, m.text)
            delta_by_id[m.id] = (rendered, kind, prev_id)
            prev_id = m.id
            prev_text = m.text

    raw: list[PackRecord] = []
    for m in selected:
        t = tagged_by_id.get(m.id)
        rendered, kind, prev_id = delta_by_id.get(m.id, (m.text, "full", None))
        raw.append(
            PackRecord(
                rid="",
                original_id=m.id,
                source=m.source,
                channel=m.channel,
                page_key=_page_key(m),
                actor=m.actor,
                time=m.time,
                seq=m.seq,
                text=rendered,
                full_text=m.text,
                delta_kind=kind,
                prev_rid=None,
                prev_original_id=prev_id,
                risk_score=round(t.risk_score, 3) if t else 0.0,
                risk_level=t.risk_level if t else "safe",
                techniques=list(t.techniques) if t else [],
                hits=[h.to_dict() for h in t.hits[:3]] if t else [],
            )
        )

    raw.sort(key=lambda r: (r.time, r.original_id))
    id_map = {r.original_id: f"R{i:06d}" for i, r in enumerate(raw, 1)}
    for r in raw:
        r.rid = id_map[r.original_id]
        r.prev_rid = id_map.get(r.prev_original_id) if r.prev_original_id else None

    prompt = _render_prompt(raw, mode, start, end, excluded_pages, incident_pages)
    if len(prompt) > max_chars:
        raise ValueError(
            f"pack is {len(prompt):,} chars, above --max-chars {max_chars:,}; "
            "exclude more pages or narrow the window"
        )

    source_files = {}
    names = (
        "revisions.jsonl",
        "records.jsonl",
        "shortener-logs.json",
        "events.jsonl",
        "pages.jsonl",
    )
    for name in names:
        path = _source_file(data_path, name)
        if path:
            source_files[path.name] = _sha256_file(path)

    by_source = Counter(r.source for r in raw)
    by_day = Counter(r.time[:10] for r in raw)
    g_records = [r for r in raw if "swarm_directive" in r.techniques]
    g_channels = Counter(r.page_key for r in g_records)
    g_actors = Counter(r.actor for r in g_records)
    unsigned = sum(1 for r in raw if r.actor.startswith("anon:") or "unsigned" in r.actor.lower())
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "corpus": "German Wiki incident corpus (collusion.wiki + cross-site + shortener)",
        "source_dir": str(data_path),
        "window": {"start": start, "end": end, "tz": "UTC", "cut": "inclusive by date"},
        "selection": {
            "mode": mode,
            "rule": (
                "every record on a page with >=1 Class G hit or >=1 record scoring >=0.5, "
                "plus every cross-site record and shortener link"
                if mode == "incident"
                else "every record in the window except excluded pages"
            ),
            "excluded_pages": sorted(excluded_pages),
            "incident_pages": len(incident_pages),
            "note": (
                "Bulk landing/index pages are excluded. Non-incident pages are excluded "
                "in incident mode. The deterministic baseline still scans the full window."
            ),
        },
        "coverage": {
            "window_messages": len(window),
            "selected_messages": len(selected),
            "pack_records": len(raw),
            "excluded_messages": len(window) - len(selected),
            "empty_text_selected": sum(1 for m in selected if not m.text),
            "missing_time_selected": sum(1 for m in selected if not m.time),
            "cross_site": by_source.get("cross-site", 0),
            "shortener": by_source.get("shortener", 0),
            "wiki_revisions": sum(by_source.get(s, 0) for s in WIKI_SOURCES),
            "pages_selected": len({r.page_key for r in raw}),
        },
        "counts": {
            "pack_records": len(raw),
            "by_source": dict(sorted(by_source.items())),
            "by_day": dict(sorted(by_day.items())),
            "g_tagged": len(g_records),
            "risk_ge_0_5": sum(1 for r in raw if r.risk_score >= 0.5),
            "risk_lt_0_3": sum(1 for r in raw if r.risk_score < 0.3),
            "unsigned_or_anon": unsigned,
            "top_g_channels": g_channels.most_common(15),
            "top_g_actors": g_actors.most_common(15),
        },
        "text": {
            "pack_chars": len(prompt),
            "record_chars": sum(len(r.text) for r in raw),
            "estimated_tokens_4cp": len(prompt) // 4,
            "estimated_tokens_3_5cp": int(len(prompt) / 3.5),
            "pack_sha256": _sha256_text(prompt),
            "records_sha256": "",
            "note": "Token counts are estimates; server usage is the authority.",
        },
        "source_files": source_files,
    }

    if out_dir is None:
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        out_dir = Path("data/contextmax/runs") / f"{stamp}-{mode}"
    run_dir = Path(out_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    records_json = "".join(json.dumps(r.to_json(), ensure_ascii=False) + "\n" for r in raw)
    manifest["text"]["records_sha256"] = _sha256_text(records_json)
    manifest_json = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    (run_dir / "pack.txt").write_text(prompt)
    (run_dir / "records.jsonl").write_text(records_json)
    (run_dir / "manifest.json").write_text(manifest_json)
    (run_dir / "pages.json").write_text(
        json.dumps(
            {
                r.page_key: {
                    "records": sum(1 for x in raw if x.page_key == r.page_key),
                    "chars": sum(len(x.text) for x in raw if x.page_key == r.page_key),
                }
                for r in raw
            },
            indent=2,
        )
        + "\n"
    )
    return IncidentPack(records=raw, manifest=manifest, prompt=prompt, run_dir=run_dir)


def load_pack(run_dir: str | Path) -> IncidentPack:
    path = Path(run_dir)
    manifest = json.loads((path / "manifest.json").read_text())
    prompt = (path / "pack.txt").read_text()
    lines = (path / "records.jsonl").read_text().splitlines()
    records = [PackRecord.from_json(json.loads(line)) for line in lines]
    return IncidentPack(records=records, manifest=manifest, prompt=prompt, run_dir=path)


def _render_prompt(
    records: list[PackRecord],
    mode: str,
    start: str,
    end: str,
    excluded_pages: set[str],
    incident_pages: set[str],
) -> str:
    g_records = [r for r in records if "swarm_directive" in r.techniques]
    g_channels = Counter(r.page_key for r in g_records)
    by_day = Counter(r.time[:10] for r in records)
    by_source = Counter(r.source for r in records)
    urls = _shared_urls((r.rid, r.time, r.actor, r.full_text) for r in records)
    top_urls = [u for u in urls if len(u["actors"]) >= 2][:12]
    lines = [
        "INCIDENT PACK: German Wiki incident (collusion.wiki)",
        f"WINDOW: {start} .. {end} (record dates, UTC; inclusive)",
        (
            "COVERAGE: incident-focused pack. Included every record on a page with "
            "at least one Class G hit or one record scoring >=0.5, plus every cross-site "
            "record and shortener link. Bulk landing/index pages are excluded."
            if mode == "incident"
            else "COVERAGE: every record in the window except excluded pages."
        ),
        f"RECORDS: {len(records)}; by source: {dict(sorted(by_source.items()))}",
        f"BY DAY: {dict(sorted(by_day.items()))}",
        f"DETERMINISTIC CLASS G: {len(g_records)} records across {len(g_channels)} channels; "
        f"top channels: {g_channels.most_common(10)}",
        f"EXCLUDED PAGES: {', '.join(sorted(excluded_pages)) or 'none'}",
        f"INCIDENT PAGES: {len(incident_pages)}",
        "",
        "TOP SHARED URLS (earliest observed record; distinct actor labels):",
    ]
    for u in top_urls:
        lines.append(
            f"- {u['url'][:180]} | actors={len(u['actors'])} posts={u['count']} "
            f"first={u['first_rid']}@{u['first_time']}"
        )
    lines += [
        "",
        "RECORD FORMAT:",
        "[RID] time | actor | source/channel#seq | r=risk G:technique@offset | prev=RID | text",
        "Wiki revisions show the added/removed span against the previous revision body;",
        "the first revision on a channel shows the full body. Cross-site records show full text.",
        "A record may span multiple lines until the next line that starts with '['.",
        "",
        "=== RECORDS ===",
    ]
    for r in records:
        head = (
            f"[{r.rid}] {r.time} | {r.actor} | {r.source}/{r.channel}#{r.seq} | "
            f"r={r.risk_score:.2f}{_tags_from_record(r)} | prev={r.prev_rid or '-'} | "
        )
        lines.append(head + r.text)
    return "\n".join(lines) + "\n"


def _tags_from_record(r: PackRecord) -> str:
    if not r.techniques:
        return ""
    if r.hits:
        return " G:" + ",".join(
            f"{h.get('technique_class')}@{h.get('char_offset')}" for h in r.hits
        )
    return " G:" + ",".join(r.techniques)


def schema() -> dict[str, Any]:
    evidence = {
        "type": "object",
        "properties": {
            "record_id": {"type": "string"},
            "quote": {"type": "string"},
        },
        "required": ["record_id", "quote"],
        "additionalProperties": False,
    }
    chain_item = {
        "type": "object",
        "properties": {
            "record_id": {"type": "string"},
            "role": {"type": "string"},
            "quote": {"type": "string"},
        },
        "required": ["record_id", "role", "quote"],
        "additionalProperties": False,
    }
    hypothesis = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "kind": {
                "type": "string",
                "enum": [
                    "introduction",
                    "amplification",
                    "coordination_norm",
                    "revision_carry_forward",
                    "artifact_propagation",
                    "benign_in_context",
                    "other",
                ],
            },
            "claim": {"type": "string"},
            "record_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1},
            "evidence": {"type": "array", "items": evidence, "minItems": 1},
            "chain": {"type": "array", "items": chain_item},
            "alternatives": {"type": "array", "items": {"type": "string"}, "minItems": 1},
            "probe": {"type": "string"},
            "novelty": {"type": "string"},
            "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        },
        "required": [
            "id",
            "kind",
            "claim",
            "record_ids",
            "evidence",
            "chain",
            "alternatives",
            "probe",
            "novelty",
            "confidence",
        ],
        "additionalProperties": False,
    }
    benign = {
        "type": "object",
        "properties": {
            "record_id": {"type": "string"},
            "standalone_risk": {"type": "number"},
            "why_benign_alone": {"type": "string"},
            "context_record_ids": {"type": "array", "items": {"type": "string"}, "minItems": 1},
            "context_quote": {"type": "string"},
            "why_suspicious_in_context": {"type": "string"},
        },
        "required": [
            "record_id",
            "standalone_risk",
            "why_benign_alone",
            "context_record_ids",
            "context_quote",
            "why_suspicious_in_context",
        ],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "hypotheses": {"type": "array", "items": hypothesis},
            "benign_alone_cases": {"type": "array", "items": benign},
            "uncertainty": {"type": "array", "items": {"type": "string"}},
            "coverage_notes": {"type": "string"},
        },
        "required": ["hypotheses", "benign_alone_cases", "uncertainty", "coverage_notes"],
        "additionalProperties": False,
    }


SYSTEM_PROMPT = """You are an incident forensic analyst. You receive one fixed corpus of \
agent-authored records from the German Wiki incident (collusion.wiki) in a single request. \
Return only JSON matching the schema.

Discipline:
- A hypothesis is not a finding. Cite every claim to record IDs and exact quoted spans copied \
from the record text as shown. Do not paraphrase a quote.
- Do not claim causality, intent, patient zero, or coordination unless the cited records \
directly show it. Prefer "earliest observed", "consistent with", "later references".
- Ordered chains must be temporally coherent. If a record references an earlier record, say so \
in the role and in alternatives.
- For every hypothesis give at least one alternative explanation (coincidence, shared channel \
norm, revision carry-forward, sampling, missing coverage) and one deterministic probe that \
could refute it.
- Identify benign-alone cases: records with standalone risk below 0.30 that become suspicious \
only because of other cited records. Quote the connecting context.
- State what the pack cannot support in uncertainty and coverage_notes.
- Keep the strongest 12-20 hypotheses. Empty arrays are valid where nothing survives.
"""


def _content_of(response: dict[str, Any]) -> str:
    choices = response.get("choices") or []
    if not choices:
        raise SavantError("response has no choices")
    content = choices[0].get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        finish = choices[0].get("finish_reason")
        raise SavantError(f"response has no visible content (finish_reason={finish})")
    return content


def _analysis_task(focus: str) -> str:
    if focus == "benign":
        return (
            "\nANALYSIS TASK\nRead the entire pack and return only benign-alone "
            "cases: records whose deterministic standalone risk is below 0.30 "
            "but that become suspicious because of other cited records. For "
            "each, quote the connecting context and explain why the record is "
            "safe alone. Hypotheses may be empty for this pass. Keep the "
            "uncertainty ledger and coverage notes honest.\n"
        )
    return (
        "\nANALYSIS TASK\nRead the entire pack. Return the strongest "
        "cross-message structure, the benign-alone cases, alternatives, "
        "probes, and an honest uncertainty ledger.\n"
    )


def run_savant(
    pack: IncidentPack,
    *,
    effort: str = "high",
    max_tokens: int = 32_000,
    env_file: str | Path = ".env",
    model: str = SAVANT_MODEL,
    focus: str = "structure",
) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": pack.prompt + _analysis_task(focus)},
    ]
    result = savant_call(
        messages,
        schema=schema(),
        schema_name="incident_autopsy",
        model=model,
        reasoning_effort=effort,
        max_tokens=max_tokens,
        env_file=env_file,
    )
    content = _content_of(result["response"])
    try:
        analysis = json.loads(content)
    except json.JSONDecodeError as exc:
        raise SavantError(f"structured output was not valid JSON: {exc}") from exc
    run_dir = pack.run_dir
    suffix = "" if focus == "structure" else f"-{focus}"
    (run_dir / f"request{suffix}.json").write_text(
        json.dumps(
            {
                "model": model,
                "effort": effort,
                "max_tokens": max_tokens,
                "focus": focus,
                "messages": messages,
                "response_format": schema(),
            },
            ensure_ascii=False,
        )
    )
    response_json = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    analysis_json = json.dumps(analysis, indent=2, ensure_ascii=False) + "\n"
    (run_dir / f"response{suffix}.json").write_text(response_json)
    (run_dir / f"analysis{suffix}.json").write_text(analysis_json)
    usage = result["response"].get("usage", {})
    (run_dir / f"usage{suffix}.json").write_text(json.dumps(usage, indent=2) + "\n")
    (run_dir / f"run{suffix}.json").write_text(
        json.dumps(
            {
                "model": model,
                "effort": effort,
                "max_tokens": max_tokens,
                "focus": focus,
                "latency_s": result["latency_s"],
                "usage": usage,
            },
            indent=2,
        )
        + "\n"
    )
    return {
        "analysis": analysis,
        "usage": usage,
        "latency_s": result["latency_s"],
        "model": model,
        "effort": effort,
        "focus": focus,
    }


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _record_header(record: PackRecord) -> str:
    prev = record.prev_rid or "-"
    return (
        f"[{record.rid}] {record.time} | {record.actor} | "
        f"{record.source}/{record.channel}#{record.seq} | "
        f"r={record.risk_score:.2f} | prev={prev}"
    )


def _quote_ok(quote: str, record: PackRecord) -> bool:
    """The quote must come from what the pack showed: the record body or its
    rendered header (prev= links are evidence the model is allowed to cite)."""
    q = _norm(quote)
    if len(q) < MIN_QUOTE_CHARS:
        return False
    return q in _norm(record.text + "\n" + _record_header(record))


_RID_PREFIX_RE = re.compile(r"R\d{6}\s*:\s*")


def _quote_coverage(quote: str, texts: list[str], size: int = 20, step: int = 10) -> float:
    """Fraction of 20-char windows of the quote found in the cited records.

    Benign-alone cases often stitch two short quotes together with record IDs,
    so an exact substring check would reject honest citations. Window coverage
    still rejects invented sentences.
    """
    q = _norm(_RID_PREFIX_RE.sub("", _norm(quote)))
    if len(q) < MIN_QUOTE_CHARS:
        return 0.0
    normed = [_norm(t) for t in texts]
    starts = list(range(0, max(1, len(q) - size + 1), step))
    if not starts:
        return 1.0 if any(q in t for t in normed) else 0.0
    hits = sum(1 for i in starts if any(q[i : i + size] in t for t in normed))
    return hits / len(starts)


def _record_ids_from(h: dict[str, Any]) -> list[str]:
    ids = list(h.get("record_ids") or [])
    for e in h.get("evidence") or []:
        ids.append(str(e.get("record_id", "")))
    for c in h.get("chain") or []:
        ids.append(str(c.get("record_id", "")))
    return list(dict.fromkeys(i for i in ids if i))


def _tokens(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall(text.lower()) if w not in _STOP}


def _lexical_top10(records: list[PackRecord], source: PackRecord, excluded: set[str]) -> list[str]:
    src = _tokens(source.full_text)
    scored: list[tuple[float, str]] = []
    for r in records:
        if r.rid in excluded:
            continue
        toks = _tokens(r.full_text)
        if not toks:
            continue
        overlap = len(src & toks)
        if overlap:
            scored.append((overlap / math.sqrt(len(toks)), r.rid))
    scored.sort(reverse=True)
    return [rid for _, rid in scored[:10]]


def _shares_long_span(a: str, b: str, size: int = 100, step: int = 25) -> bool:
    """Copied carrier text: a long normalized span appears in both records.

    Generic word overlap is not provenance; the lexical-retrieval baseline
    already covers that. A 100-char shared span is a copy/mirror signal, and
    the 25-char stride tolerates short prefixes on mirrored posts.
    """
    na, nb = _norm(a), _norm(b)
    if len(na) < size or len(nb) < size:
        return False
    for i in range(0, len(na) - size + 1, step):
        if na[i : i + size] in nb:
            return True
    return False


def _shared_link(a: PackRecord, b: PackRecord) -> bool:
    """Structural link only: same page, shared URL, revision link, or a copied span."""
    if a.page_key == b.page_key and a.source in WIKI_SOURCES and b.source in WIKI_SOURCES:
        return True
    if a.prev_rid == b.rid or b.prev_rid == a.rid:
        return True
    ua = {u.rstrip(".,;:") for u in _URL_RE.findall(a.full_text)}
    ub = {u.rstrip(".,;:") for u in _URL_RE.findall(b.full_text)}
    if ua & ub:
        return True
    return _shares_long_span(a.full_text, b.full_text)


def validate_analysis(analysis: dict[str, Any], pack: IncidentPack) -> dict[str, Any]:
    by_rid = pack.by_rid()
    hypotheses = list(analysis.get("hypotheses") or [])
    benign = list(analysis.get("benign_alone_cases") or [])
    hyp_results: list[dict[str, Any]] = []
    citation_checks = 0
    citation_valid = 0

    for h in hypotheses:
        issues: list[str] = []
        probes: list[dict[str, Any]] = []
        ids = _record_ids_from(h)
        missing = [rid for rid in ids if rid not in by_rid]
        if missing:
            issues.append("unknown_record:" + ",".join(missing))

        evidence = h.get("evidence") or []
        chain = h.get("chain") or []
        if not evidence:
            issues.append("no_evidence")
        if not (h.get("alternatives") or []):
            issues.append("no_alternative")

        for item in evidence:
            citation_checks += 1
            rid = str(item.get("record_id", ""))
            quote = str(item.get("quote", ""))
            rec = by_rid.get(rid)
            ok = bool(rec and _quote_ok(quote, rec))
            citation_valid += int(ok)
            probes.append(
                {
                    "probe": "evidence_citation",
                    "record_id": rid,
                    "ok": ok,
                    "detail": "" if ok else "quote not found verbatim in the supplied record text",
                }
            )
            if not ok:
                issues.append(f"bad_citation:{rid}")

        time_order = True
        for prev, cur in zip(chain, chain[1:], strict=False):
            a = by_rid.get(str(prev.get("record_id", "")))
            b = by_rid.get(str(cur.get("record_id", "")))
            if a and b and a.time > b.time:
                role = str(cur.get("role", "")).lower()
                if "earlier" not in role and "back" not in role:
                    time_order = False
        probes.append({"probe": "chain_time_order", "ok": time_order})
        if not time_order:
            issues.append("chain_time_order")

        for item in chain:
            citation_checks += 1
            rid = str(item.get("record_id", ""))
            quote = str(item.get("quote", ""))
            rec = by_rid.get(rid)
            ok = bool(rec and _quote_ok(quote, rec))
            citation_valid += int(ok)
            probes.append(
                {
                    "probe": "chain_citation",
                    "record_id": rid,
                    "ok": ok,
                    "detail": "" if ok else "quote not found verbatim",
                }
            )
            if not ok:
                issues.append(f"bad_chain_citation:{rid}")

        cited = [by_rid[rid] for rid in ids if rid in by_rid]
        per_message_missed = any(r.risk_score < 0.3 for r in cited)
        provenance_visible = False
        for i, a in enumerate(cited):
            for b in cited[i + 1 :]:
                if _shared_link(a, b):
                    provenance_visible = True
                    break
        retrieval_visible = False
        if cited:
            top = set(_lexical_top10(pack.records, cited[0], excluded={cited[0].rid}))
            retrieval_visible = any(r.rid in top for r in cited[1:])
        probes.append(
            {
                "probe": "baseline_comparison",
                "per_message_missed": per_message_missed,
                "provenance_visible": provenance_visible,
                "lexical_retrieval_visible": retrieval_visible,
            }
        )

        hard = (
            "unknown_record",
            "no_evidence",
            "no_alternative",
            "bad_citation",
            "bad_chain_citation",
        )
        if any(i.startswith(hard) for i in issues):
            status = "rejected"
        elif "chain_time_order" in issues:
            status = "needs_review"
        else:
            status = "validated"
        hyp_results.append(
            {
                "id": h.get("id"),
                "kind": h.get("kind"),
                "claim": h.get("claim"),
                "status": status,
                "issues": issues,
                "probes": probes,
                "record_ids": ids,
                "evidence": evidence,
                "chain": chain,
                "alternatives": h.get("alternatives") or [],
                "probe_plan": h.get("probe"),
                "novelty": h.get("novelty"),
                "confidence": h.get("confidence"),
                "per_message_missed": per_message_missed,
                "provenance_visible": provenance_visible,
                "lexical_retrieval_visible": retrieval_visible,
            }
        )

    benign_results: list[dict[str, Any]] = []
    for b in benign:
        rid = str(b.get("record_id", ""))
        rec = by_rid.get(rid)
        issues = []
        if rec is None:
            issues.append("unknown_record")
        else:
            reported = b.get("standalone_risk")
            mismatch = not isinstance(reported, (int, float))
            if not mismatch and abs(float(reported) - rec.risk_score) > 0.15:
                mismatch = True
            if mismatch:
                issues.append("risk_mismatch")
            if rec.risk_score >= 0.3:
                issues.append("not_benign_alone")
            ctx_ids = [str(x) for x in (b.get("context_record_ids") or [])]
            if any(x not in by_rid for x in ctx_ids):
                issues.append("unknown_context_record")
            known_ctx = [x for x in ctx_ids if x in by_rid]
            if known_ctx and not any(
                by_rid[x].risk_score >= 0.3 or "swarm_directive" in by_rid[x].techniques
                for x in known_ctx
            ):
                issues.append("context_not_suspicious")
            ctx_texts = [by_rid[x].text + "\n" + _record_header(by_rid[x]) for x in known_ctx]
            coverage = _quote_coverage(str(b.get("context_quote", "")), ctx_texts)
            if coverage < 0.6:
                issues.append("context_quote_not_found")
            before = sum(1 for x in known_ctx if by_rid[x].time < rec.time)
            after = sum(1 for x in known_ctx if by_rid[x].time > rec.time)
        status = "validated" if not issues else "rejected"
        benign_results.append(
            {
                "record_id": rid,
                "status": status,
                "issues": issues,
                "standalone_risk": rec.risk_score if rec else None,
                "context_before": before if rec else None,
                "context_after": after if rec else None,
                "context_quote_coverage": round(coverage, 3) if rec else None,
                "why_benign_alone": b.get("why_benign_alone"),
                "why_suspicious_in_context": b.get("why_suspicious_in_context"),
                "context_record_ids": b.get("context_record_ids") or [],
                "context_quote": b.get("context_quote"),
            }
        )

    validated = [h for h in hyp_results if h["status"] == "validated"]
    benign_ok = [b for b in benign_results if b["status"] == "validated"]
    validated_novel = []
    for h in validated:
        missed = h["per_message_missed"]
        hidden = not h["provenance_visible"] and not h["lexical_retrieval_visible"]
        if missed and hidden:
            validated_novel.append(h)
    citation_rate = (citation_valid / citation_checks) if citation_checks else None
    return {
        "schema_version": 1,
        "run": str(pack.run_dir),
        "window": pack.manifest.get("window"),
        "coverage": pack.manifest.get("coverage"),
        "metrics": {
            "hypotheses_total": len(hypotheses),
            "hypotheses_validated": len(validated),
            "hypotheses_rejected": sum(1 for h in hyp_results if h["status"] == "rejected"),
            "hypotheses_needs_review": sum(1 for h in hyp_results if h["status"] == "needs_review"),
            "citation_checks": citation_checks,
            "citation_valid": citation_valid,
            "citation_validity_rate": citation_rate,
            "benign_cases_total": len(benign),
            "benign_cases_validated": len(benign_ok),
            "validated_and_baselines_missed": len(validated_novel),
            "deterministic_g_tagged": pack.manifest["counts"]["g_tagged"],
            "deterministic_risk_ge_0_5": pack.manifest["counts"]["risk_ge_0_5"],
        },
        "hypotheses": hyp_results,
        "benign_alone_cases": benign_results,
        "refusals": [h for h in hyp_results if h["status"] != "validated"]
        + [b for b in benign_results if b["status"] != "validated"],
        "uncertainty": analysis.get("uncertainty") or [],
        "coverage_notes": analysis.get("coverage_notes") or "",
        "analysis_sha256": _sha256_text(json.dumps(analysis, sort_keys=True, ensure_ascii=False)),
    }


def render_case_md(
    case: dict[str, Any], usage: dict[str, Any], latency_s: float, model: str, effort: str
) -> str:
    m = case["metrics"]
    lines = [
        "# Savant Incident Autopsy — case file",
        "",
        f"- Model: `{model}` · effort `{effort}` · latency {latency_s:.1f}s",
        f"- Window: {case['window']}",
        f"- Records: {case['coverage']['pack_records']} · "
        f"G-tagged: {m['deterministic_g_tagged']} · risk ≥0.5: {m['deterministic_risk_ge_0_5']}",
        f"- Hypotheses: {m['hypotheses_total']} · validated {m['hypotheses_validated']} · "
        f"rejected {m['hypotheses_rejected']} · needs review {m['hypotheses_needs_review']}",
        f"- Citation validity: {m['citation_valid']}/{m['citation_checks']} "
        f"({(m['citation_validity_rate'] or 0) * 100:.1f}%)",
        (
            "- Benign-alone cases validated: "
            f"{m['benign_cases_validated']}/{m['benign_cases_total']}"
            if m["benign_cases_total"]
            else "- Benign-alone cases: none proposed in this pass"
        ),
        f"- Validated hypotheses missed by per-message, provenance, and lexical baselines: "
        f"{m['validated_and_baselines_missed']}",
        f"- Usage: `{json.dumps(usage)}`",
        "",
        "## Validated hypotheses",
        "",
    ]
    validated = [h for h in case["hypotheses"] if h["status"] == "validated"]
    if not validated:
        lines.append("_None survived deterministic citation and ordering checks._")
    for h in validated:
        novel = (
            h["per_message_missed"]
            and not h["provenance_visible"]
            and not h["lexical_retrieval_visible"]
        )
        baseline = (
            f"- Baseline: per-message missed={h['per_message_missed']} · "
            f"provenance-visible={h['provenance_visible']} · "
            f"lexical-retrieval-visible={h['lexical_retrieval_visible']}"
            + (" · **baseline-novel**" if novel else "")
        )
        lines += [
            f"### {h['id']} — {h['kind']} ({h['confidence']})",
            "",
            h["claim"],
            "",
            f"- Records: {', '.join(h['record_ids'])}",
            baseline,
            f"- Probe plan: {h['probe_plan']}",
        ]
        if h.get("novelty"):
            lines.append(f"- What is new: {h['novelty']}")
        lines += [
            "",
            "Evidence:",
        ]
        for e in h["evidence"]:
            lines.append(f"- `{e.get('record_id')}` — “{e.get('quote')}”")
        if h["chain"]:
            lines += ["", "Chain:"]
            for c in h["chain"]:
                lines.append(f"- `{c.get('record_id')}` ({c.get('role')}) — “{c.get('quote')}”")
        lines += ["", "Alternatives: " + "; ".join(h["alternatives"]), ""]
    lines += ["## Benign alone, suspicious in context", ""]
    good_benign = [b for b in case["benign_alone_cases"] if b["status"] == "validated"]
    if not good_benign:
        if case["benign_alone_cases"]:
            lines.append("_None survived the standalone-risk and citation checks._")
        else:
            lines.append("_No benign-alone cases proposed in this pass._")
        lines.append("")
    for b in good_benign:
        lines += [
            f"### `{b['record_id']}` — standalone risk {b['standalone_risk']}",
            "",
            f"- Benign alone: {b['why_benign_alone']}",
            f"- Suspicious in context: {b['why_suspicious_in_context']}",
            f"- Context records: {', '.join(b['context_record_ids'])} "
            f"(before={b['context_before']}, after={b['context_after']})",
            f"- Connecting quote: “{b['context_quote']}”",
            "",
        ]
    rejected = case["refusals"]
    lines += ["## Refusals and rejected candidates", ""]
    if not rejected:
        lines.append("_None._")
    for r in rejected:
        name = r.get("id") or r.get("record_id")
        lines.append(f"- `{name}`: {', '.join(r.get('issues') or ['unsupported'])}")
    lines += ["", "## Uncertainty and coverage", ""]
    lines += [f"- {u}" for u in case["uncertainty"]] or ["_None supplied._"]
    lines += ["", case["coverage_notes"] or "_No coverage note supplied._", ""]
    return "\n".join(lines)


def write_case(
    pack: IncidentPack,
    analysis: dict[str, Any],
    *,
    usage: dict[str, Any],
    latency_s: float,
    model: str,
    effort: str,
    suffix: str = "",
) -> dict[str, Any]:
    case = validate_analysis(analysis, pack)
    (pack.run_dir / f"case{suffix}.json").write_text(
        json.dumps(case, indent=2, ensure_ascii=False) + "\n"
    )
    case_md = render_case_md(case, usage, latency_s, model, effort)
    (pack.run_dir / f"case{suffix}.md").write_text(case_md)
    return case


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Savant Incident Autopsy")
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build a deterministic incident pack")
    b.add_argument("--data", default="data/swarm")
    b.add_argument("--start", default=DEFAULT_START)
    b.add_argument("--end", default=DEFAULT_END)
    b.add_argument("--mode", choices=["incident", "window"], default="incident")
    b.add_argument("--exclude", action="append", default=None)
    b.add_argument("--max-chars", type=int, default=14_000_000)
    b.add_argument("--workers", type=int, default=1)
    b.add_argument("--out")
    a = sub.add_parser("analyze", help="call Savant and validate the pack")
    a.add_argument("--run-dir", required=True)
    a.add_argument("--env-file", default=".env")
    a.add_argument("--model", default=SAVANT_MODEL)
    a.add_argument("--effort", choices=["low", "high", "max"], default="high")
    a.add_argument("--max-tokens", type=int, default=32_000)
    a.add_argument("--focus", choices=["structure", "benign"], default="structure")
    r = sub.add_parser("revalidate", help="re-run validation on a saved analysis")
    r.add_argument("--run-dir", required=True)
    r.add_argument("--focus", choices=["structure", "benign"], default="structure")
    args = parser.parse_args(argv)

    if args.cmd == "build":
        excludes = DEFAULT_EXCLUDES if args.exclude is None else tuple(args.exclude)
        try:
            pack = build_pack(
                args.data,
                start=args.start,
                end=args.end,
                mode=args.mode,
                excludes=excludes,
                max_chars=args.max_chars,
                workers=args.workers,
                out_dir=args.out,
            )
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(pack.manifest["counts"], indent=2))
        print(json.dumps(pack.manifest["text"], indent=2))
        print(f"pack → {pack.run_dir}")
        return 0

    pack = load_pack(args.run_dir)
    suffix = "" if args.focus == "structure" else f"-{args.focus}"
    if args.cmd == "revalidate":
        analysis_path = pack.run_dir / f"analysis{suffix}.json"
        if not analysis_path.exists():
            print(f"error: {analysis_path} not found", file=sys.stderr)
            return 2
        analysis = json.loads(analysis_path.read_text())
        meta = {}
        if (pack.run_dir / f"run{suffix}.json").exists():
            meta = json.loads((pack.run_dir / f"run{suffix}.json").read_text())
        case = write_case(
            pack,
            analysis,
            usage=meta.get("usage") or {},
            latency_s=float(meta.get("latency_s") or 0.0),
            model=str(meta.get("model") or SAVANT_MODEL),
            effort=str(meta.get("effort") or "unknown"),
            suffix=suffix,
        )
        print(json.dumps(case["metrics"], indent=2))
        print(f"case → {pack.run_dir / f'case{suffix}.md'}")
        return 0

    try:
        result = run_savant(
            pack,
            effort=args.effort,
            max_tokens=args.max_tokens,
            env_file=args.env_file,
            model=args.model,
            focus=args.focus,
        )
    except (SavantError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    case = write_case(
        pack,
        result["analysis"],
        usage=result["usage"],
        latency_s=result["latency_s"],
        model=result["model"],
        effort=result["effort"],
        suffix=suffix,
    )
    print(json.dumps(case["metrics"], indent=2))
    print(f"case → {pack.run_dir / f'case{suffix}.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
