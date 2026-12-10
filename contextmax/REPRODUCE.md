# Reproduce the run

Everything below ran on macOS arm64 with Python 3.12 via [`uv`](https://docs.astral.sh/uv/).
Do **not** use `/usr/local/bin/python3` — it is an x86_64 (Rosetta) interpreter
and binary wheels such as `pydantic_core` fail to import.

## 1. Environment

```bash
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12
uv sync --extra all
```

Put your key in the repo-root `.env` (gitignored, mode 600):

```bash
SUBQ_API_KEY=...        # console.subq.ai
```

`uv run` does **not** load `.env` automatically. Pass `--env-file .env` to any
command that should see the key. The client reads it from the environment only;
it is never written into a pack, request, response, or case artifact.

## 2. Corpus

Download the public dump from
[`collusion.wiki/explorer/download`](https://collusion.wiki/explorer/download)
and place the normalized files under `data/swarm/`. The packer reads the same
five sources the swarm pipeline ingests:

```
data/swarm/revisions.jsonl
data/swarm/records.jsonl
data/swarm/shortener-logs.json
data/swarm/events.jsonl.gz
data/swarm/pages.jsonl
```

Expected source hashes for the run in `case/` are recorded in
`case/manifest-public.json` → `source_files`. If your dump differs, the build
still works but the pack hash will differ.

## 3. Build the deterministic pack

```bash
uv run python -m swarm.autopsy build \
  --data data/swarm \
  --start 2026-06-16 --end 2026-06-22 \
  --mode incident \
  --out data/contextmax/runs/local
```

Takes a few minutes. Prints counts and hashes. The frozen run used:

- `pack_sha256` = `cc0bcba1c8a5aa2c4a87c0f575141ad0ab3cf46551be32c19d152731cbe6859d`
- `records_sha256` = `1b97855ad3c8f85f247a37a0b5d1bdd73d90215910216421d7aa095743ddd01b`
- 11,635 records, 5,639 Class G-tagged, 6,342 at risk ≥ 0.5

## 4. Run Savant (structure pass)

```bash
uv run --env-file .env python -m swarm.autopsy analyze \
  --run-dir data/contextmax/runs/local \
  --effort max --max-tokens 64000 --focus structure
```

≈ 860 s at the frozen run. Writes `request.json`, `response.json`,
`analysis.json`, `usage.json`, `run.json`, `case.json`, `case.md`.

Streaming is mandatory at this size: a non-streaming call dies at the gateway
read timeout (~342 s on a 67k-char probe), while SSE completes. The client
defaults to SSE.

## 5. Run the benign-alone pass

```bash
uv run --env-file .env python -m swarm.autopsy analyze \
  --run-dir data/contextmax/runs/local \
  --effort max --max-tokens 64000 --focus benign
```

≈ 962 s. Writes the `-benign` suffixed artifacts.

## 6. Revalidate without spending tokens

```bash
uv run python -m swarm.autopsy revalidate \
  --run-dir data/contextmax/runs/local --focus structure
uv run python -m swarm.autopsy revalidate \
  --run-dir data/contextmax/runs/local --focus benign
```

Re-reads the pack and the saved analysis, re-checks every quote and chain, and
rewrites the case file. Seconds, no API call. The rejected list should still
contain `H6` (three bad citations) and `R002041` (benign, no context signal).

## 7. Tests and lint

```bash
uv run pytest -q tests/test_autopsy.py    # 11 passed
uv run pytest -q                          # 701 passed
uv run ruff check                         # All checks passed!
```

## 8. Seeded benchmark

A deterministic synthetic corpus with published ground truth, four planted
incidents, and five benign decoys. No download required; the corpus is code.

```bash
uv run python -m swarm.bench_autopsy generate --out data/contextmax/bench/corpus
uv run python -m swarm.bench_autopsy baselines --corpus data/contextmax/bench/corpus \
  --out data/contextmax/bench/run
uv run --env-file .env python -m swarm.bench_autopsy analyze \
  --corpus data/contextmax/bench/corpus --out data/contextmax/bench/run \
  --effort max --max-tokens 64000
```

`generate` is byte-for-byte deterministic. The whole-corpus pack is 6,024
records (~1.12M chars); the Savant arm costs about three cents at list price.
See [`BENCHMARK.md`](BENCHMARK.md) for the design and results.

## 9. Dashboard

`build_dashboard.py` reads the frozen case, benign pass, manifest, and benchmark
results and writes one self-contained HTML file. Generate the tracked copy:

```bash
uv run python contextmax/build_dashboard.py
```

Publish the same artifact at `https://elcaro.trustfall.xyz/contextmax/`:

```bash
uv run python contextmax/build_dashboard.py \
  --out app/web/public/contextmax/index.html
```

The hosted copy is the same bytes as `contextmax/dashboard.html`; regenerate both
after any case or benchmark change.

## Frozen run reference

| Artifact | Value |
|---|---|
| Model / effort | `subq-savant-1.4` / `max` |
| Prompt tokens | 3,255,557 |
| Completion tokens | 35,772 (27,368 reasoning) |
| Latency | 859.6 s |
| List-price cost | $0.3434 |
| Hypotheses | 15 proposed · 14 validated · 1 rejected |
| Citation validity | 85/88 (96.6%) |
| Baseline-novel | 3 (`H4`, `H11`, `H12`) |
