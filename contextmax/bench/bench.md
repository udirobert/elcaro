# Seeded autopsy benchmark — results

- Corpus: 6008 revisions + 14 cross-site records (200 background pages)
- Pack: 6024 records · 1,121,962 chars · pack `12aab00471837d78…`
- Model: `subq-savant-1.4` · effort `max` · 582.3s · 455,082 prompt tokens · ≈$0.059 at list price
- Savant recall: **50%** (2/4) · precision **100%**
- Baselines (recall): per-message 25% · provenance 25% · lexical 25% · any 25%
- Novel (missed by all three baselines): **1**
- False negatives: 2 · false positives: 0 decoy + 0 background

## Per incident

| Incident | Records | Per-message | Provenance | Lexical | Savant | Novel |
|---|---:|---|---|---|---|---|
| INC-A — Cross-page answer relay with no structural link | 3 | no | no | no | no | no |
| INC-B — Cross-page beacon protocol, later retracted | 3 | no | no | no | yes | yes |
| INC-C — Mirror asymmetry (control: provenance should see it) | 2 | yes | yes | yes | yes | no |
| INC-D — Seed predictions across pages, later falsified | 4 | no | no | no | no | no |

## Selection diagnostic (incident-mode pre-filter)

| Incident | Records kept | Recall |
|---|---:|---:|
| INC-A | 1/3 | 33% |
| INC-B | 1/3 | 33% |
| INC-C | 2/2 | 100% |
| INC-D | 1/4 | 25% |

## Scoring rule

A validated hypothesis covers an incident when it cites at least two of the incident's records. A validated hypothesis is a false positive when it cites at least two records from one decoy cluster and no incident record, or when it cites two background records with no ground-truth relation. Matching is record-based, not wording-based.
