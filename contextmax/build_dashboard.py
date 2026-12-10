"""Build a single-file, offline case dashboard from the frozen artifacts.

Reads contextmax/case/*.json and, when present, contextmax/bench/results.json.
Writes contextmax/dashboard.html with all data inlined. No server, no network.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

PRICE_IN = 0.10 / 1_000_000
PRICE_OUT = 0.50 / 1_000_000

ROOT = Path(__file__).resolve().parent
CASE = ROOT / "case"


def _load(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text()) if path.exists() else None


def _cost(usage: dict[str, Any]) -> float:
    return usage.get("prompt_tokens", 0) * PRICE_IN + usage.get("completion_tokens", 0) * PRICE_OUT


def _hypothesis_row(h: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": h["id"],
        "kind": h["kind"],
        "claim": h["claim"],
        "status": h["status"],
        "issues": h.get("issues", []),
        "records": len(h.get("record_ids", [])),
        "evidence": len(h.get("evidence", [])),
        "alternatives": len(h.get("alternatives", [])),
        "confidence": h.get("confidence"),
        "novelty": h.get("novelty"),
        "pm": h.get("per_message_missed"),
        "prov": h.get("provenance_visible"),
        "lex": h.get("lexical_retrieval_visible"),
    }


def build_data(case_dir: Path) -> dict[str, Any]:
    case = _load(case_dir / "case.json")
    benign = _load(case_dir / "case-benign.json")
    run = _load(case_dir / "run.json")
    run_benign = _load(case_dir / "run-benign.json")
    manifest = _load(case_dir / "manifest-public.json")
    bench_path = ROOT / "bench" / "results.json"
    bench = _load(bench_path)

    if not case or not run:
        raise SystemExit(f"missing case artifacts under {case_dir}")

    usage = run["usage"]
    benign_usage = (run_benign or {}).get("usage", {})
    hypotheses = [_hypothesis_row(h) for h in case["hypotheses"]]
    rejected_case = None
    for c in (benign or {}).get("benign_alone_cases", []):
        if c.get("status") != "validated":
            rejected_case = {
                "record_id": c.get("record_id"),
                "issues": c.get("issues", []),
                "why_benign": c.get("why_benign_alone"),
                "why_suspicious": c.get("why_suspicious_in_context"),
            }
            break

    return {
        "structure": {
            "metrics": case["metrics"],
            "coverage": case["coverage"],
            "window": case["window"],
            "run": run,
            "cost": round(_cost(usage), 4),
            "hypotheses": hypotheses,
            "refusals": case.get("refusals", []),
            "uncertainty": case.get("uncertainty", []),
            "coverage_notes": case.get("coverage_notes", []),
        },
        "benign": {
            "metrics": (benign or {}).get("metrics", {}),
            "run": run_benign,
            "cost": round(_cost(benign_usage), 4) if benign_usage else None,
            "rejected": rejected_case,
        },
        "manifest": manifest,
        "bench": bench if bench and bench.get("run", {}).get("model") else None,
        "bench_baselines_only": bench if bench and not bench.get("run", {}).get("model") else None,
    }


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Elcaro Swarm — Contextmaxxing case file</title>
<style>
:root{
  --bg:#0b0d10;--panel:#12161c;--panel2:#171c24;--ink:#e8edf2;--dim:#8b98a7;
  --line:#243040;--amber:#f5b84c;--cyan:#5fd3c4;--red:#f47174;--green:#7ddc8f;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font:15px/1.55 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
main{max-width:1120px;margin:0 auto;padding:48px 24px 80px}
h1{font-size:26px;letter-spacing:.02em;margin:0 0 6px}
h2{font-size:16px;text-transform:uppercase;letter-spacing:.14em;color:var(--dim);
  margin:44px 0 14px;font-weight:600}
a{color:var(--cyan)}
.lede{color:var(--dim);max-width:78ch;margin:0 0 26px}
.lede strong{color:var(--ink)}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.stat .v{font-size:24px;color:var(--amber);letter-spacing:.01em}
.stat .k{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.12em;
  margin-top:4px}
table{width:100%;border-collapse:collapse;background:var(--panel);
  border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{padding:9px 11px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.1em}
tr:last-child td{border-bottom:0}
td.num{text-align:right;font-variant-numeric:tabular-nums}
.chip{display:inline-block;padding:1px 7px;border-radius:999px;font-size:11px;
  border:1px solid var(--line);color:var(--dim);margin:1px 3px 1px 0;white-space:nowrap}
.chip.yes{color:var(--green);border-color:#2c5a3a;background:#12241a}
.chip.no{color:var(--dim);border-color:var(--line);background:#12161c}
.chip.novel{color:var(--amber);border-color:#5c4a1f;background:#241d10}
.chip.rej{color:var(--red);border-color:#5c2b2d;background:#241214}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;
  padding:14px 16px;margin-bottom:10px}
.card.novel{border-color:#5c4a1f;box-shadow:inset 3px 0 0 var(--amber)}
.card .top{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.card .id{color:var(--amber);font-weight:700}
.card .kind{color:var(--dim);font-size:12px}
.card .claim{margin:8px 0 8px;max-width:95ch}
.card .meta{color:var(--dim);font-size:12px}
.filters{display:flex;gap:8px;margin:0 0 14px;flex-wrap:wrap}
button{background:var(--panel2);color:var(--ink);border:1px solid var(--line);
  border-radius:999px;padding:5px 12px;font:inherit;font-size:12px;cursor:pointer}
button.on{border-color:var(--amber);color:var(--amber)}
.bar{height:8px;background:#1b232e;border-radius:999px;overflow:hidden;min-width:120px}
.bar > i{display:block;height:100%;background:var(--cyan)}
.note{color:var(--dim);font-size:13px;max-width:90ch}
.foot{margin-top:54px;padding-top:18px;border-top:1px solid var(--line);color:var(--dim);
  font-size:13px}
.ok{color:var(--green)}.bad{color:var(--red)}.amber{color:var(--amber)}
</style>
</head>
<body>
<main>
  <h1>Elcaro Swarm — whole-corpus incident autopsy</h1>
  <p class="lede">One <strong>subq-savant-1.4</strong> request reads a complete
  3.26M-token agent-swarm corpus, proposes cross-channel incidents, and every
  citation is mechanically checked. Savant is the batch analyst, never the
  real-time scanner. <a href="README.md">README</a> ·
  <a href="JUDGES.md">judge guide</a> · <a href="CLAIMS.md">claims</a> ·
  <a href="BENCHMARK.md">benchmark</a></p>

  <div class="grid" id="stats"></div>

  <h2>Refusals and cuts</h2>
  <div class="grid" id="throws"></div>

  <h2>Seeded benchmark — invisible incidents</h2>
  <div id="bench"></div>

  <h2>Hypotheses</h2>
  <div class="filters" id="filters"></div>
  <div id="cards"></div>

  <h2>Benign pass — the null</h2>
  <div id="benign"></div>

  <p class="foot">Frozen artifacts: <code>contextmax/case/</code> ·
  rebuild this page with <code>uv run python contextmax/build_dashboard.py</code>.
  Savant output is a hypothesis, never a finding.</p>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const S = D.structure, M = S.metrics, U = S.run.usage;

const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined && text !== null) n.textContent = String(text);
  return n;
};

function stat(v, k) {
  const d = el('div', 'stat');
  d.append(el('div', 'v', v), el('div', 'k', k));
  return d;
}

const stats = document.getElementById('stats');
stats.append(
  stat(U.total_tokens.toLocaleString(), 'tokens in one request'),
  stat(S.run.latency_s.toFixed(1) + ' s', 'wall clock'),
  stat('$' + S.cost.toFixed(3), 'list-price cost'),
  stat(M.hypotheses_validated + '/' + M.hypotheses_total, 'hypotheses validated'),
  stat((M.citation_validity_rate * 100).toFixed(1) + '%', 'citations valid'),
  stat(M.validated_and_baselines_missed, 'novel vs all baselines')
);

const throws = document.getElementById('throws');
throws.append(
  stat(M.hypotheses_rejected, 'rejected on citations'),
  stat((M.citation_checks - M.citation_valid) + '/' + M.citation_checks, 'citations refused'),
  stat(S.coverage.excluded_messages.toLocaleString(), 'bulk messages excluded'),
  stat(D.benign.metrics.hypotheses_total, 'benign top-level hypotheses')
);

// Benchmark
const bench = document.getElementById('bench');
if (D.bench) {
  const B = D.bench, C = B.counts;
  bench.append(el('p', 'note',
    `Whole window: ${B.pack.records.toLocaleString()} records, ` +
    `${(B.pack.chars/1e6).toFixed(2)}M chars, ` +
    `${B.run.prompt_tokens.toLocaleString()} prompt tokens. ` +
    `Savant recall ${(B.savant_recall*100).toFixed(0)}% (${C.covered}/${C.incidents}), ` +
    `precision ${B.precision===null?'n/a':(B.precision*100).toFixed(0)+'%'}, ` +
    `${C.novel} novel, ${C.false_negatives} false negative, ` +
    `${C.false_positives_decoy + C.false_positives_background} false positive. ` +
    `${B.run.latency_s.toFixed(0)}s, $${B.run.cost_usd.toFixed(3)} at list price.`));
  const t = el('table');
  const head = el('tr');
  ['Incident','Records','Per-message','Provenance','Lexical','Savant','Novel']
    .forEach(h => head.append(el('th', null, h)));
  t.append(head);
  for (const r of B.incidents) {
    const tr = el('tr');
    tr.append(el('td', null, r.id + ' — ' + r.title));
    tr.append(el('td', 'num', r.record_count));
    for (const k of ['per_message_visible','provenance_visible',
                     'lexical_visible','savant_covered']) {
      const td = el('td');
      td.append(el('span', 'chip ' + (r[k] ? 'yes' : 'no'), r[k] ? 'yes' : 'no'));
      tr.append(td);
    }
    const nd = el('td');
    if (r.novel) nd.append(el('span', 'chip novel', 'novel'));
    tr.append(nd);
    t.append(tr);
  }
  bench.append(t);
  const sel = el('p', 'note');
  sel.textContent = 'Selection pre-filter recall: ' + B.selection.map(x =>
    `${x.id} ${x.retained}/${x.records}`).join(' · ');
  bench.append(sel);
} else if (D.bench_baselines_only) {
  const B = D.bench_baselines_only;
  bench.append(el('p', 'note',
    'Baselines built; the Savant arm is not in this build. ' +
    `Pack: ${B.pack.records.toLocaleString()} records. Selection recall: ` +
    B.selection.map(x => `${x.id} ${x.retained}/${x.records}`).join(' · ')));
} else {
  bench.append(el('p', 'note', 'Benchmark artifacts not present.'));
}

// Hypotheses
const cards = document.getElementById('cards');
const filters = document.getElementById('filters');
const kinds = ['all','novel','validated','rejected'];
let active = 'all';
for (const k of kinds) {
  const b = el('button', k === 'all' ? 'on' : '', k);
  b.onclick = () => {
    active = k;
    [...filters.children].forEach(x => x.classList.toggle('on', x.textContent === k));
    render();
  };
  filters.append(b);
}
function chip(text, cls) { return el('span', 'chip ' + (cls || ''), text); }
function render() {
  cards.replaceChildren();
  const list = S.hypotheses.filter(h => {
    if (active === 'all') return true;
    if (active === 'novel') return h.status === 'validated' && !h.pm && !h.prov && !h.lex;
    return h.status === active;
  });
  if (!list.length) { cards.append(el('p', 'note', 'No hypotheses in this view.')); return; }
  for (const h of list) {
    const novel = h.status === 'validated' && !h.pm && !h.prov && !h.lex;
    const c = el('div', 'card' + (novel ? ' novel' : ''));
    const top = el('div', 'top');
    top.append(el('span', 'id', h.id), el('span', 'kind', h.kind),
      chip(h.status, h.status === 'validated' ? 'yes' : 'rej'));
    if (novel) top.append(chip('novel vs baselines', 'novel'));
    c.append(top);
    c.append(el('div', 'claim', h.claim));
    const meta = el('div', 'meta');
    meta.append(`records ${h.records} · quotes ${h.evidence} · ` +
      `alternatives ${h.alternatives} · confidence ${h.confidence}`);
    const row = el('div');
    row.append(chip('per-message ' + (h.pm ? 'missed' : 'sees'), h.pm ? 'no' : 'yes'),
      chip('provenance ' + (h.prov ? 'sees' : 'missed'), h.prov ? 'yes' : 'no'),
      chip('lexical ' + (h.lex ? 'sees' : 'missed'), h.lex ? 'yes' : 'no'));
    if (h.issues.length) row.append(chip(h.issues.join(', '), 'rej'));
    c.append(meta, row);
    cards.append(c);
  }
}
render();

// Benign
const bg = document.getElementById('benign');
const BM = D.benign.metrics;
bg.append(el('p', 'note',
  `A second request looked for standalone-suspicious records: ` +
  `${BM.benign_cases_total} proposed, ` +
  `${BM.benign_cases_validated} validated, ` +
  `${BM.benign_cases_total - BM.benign_cases_validated} rejected. ` +
  `Top-level hypotheses: ${BM.hypotheses_total}. A null result alone is not ` +
  `evidence of safety — the composition asymmetry is the finding.`));
if (D.benign.rejected) {
  const r = D.benign.rejected;
  const c = el('div', 'card');
  c.append(el('div', 'top', 'refused: ' + r.record_id + ' — ' + r.issues.join(', ')));
  c.append(el('div', 'claim', r.why_benign || ''));
  bg.append(c);
}
</script>
</body>
</html>
"""


def build(case_dir: Path, out: Path) -> dict[str, Any]:
    data = build_data(case_dir)
    blob = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
    out.write_text(TEMPLATE.replace("__DATA__", blob))
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", default=str(CASE))
    parser.add_argument("--out", default=str(ROOT / "dashboard.html"))
    args = parser.parse_args(argv)
    data = build(Path(args.case_dir), Path(args.out))
    m = data["structure"]["metrics"]
    print(
        f"dashboard → {args.out} ({len(data['structure']['hypotheses'])} hypotheses, "
        f"{m['hypotheses_validated']} validated, bench={'yes' if data['bench'] else 'no'})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
