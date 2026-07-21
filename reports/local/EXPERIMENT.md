# Checked local-model experiment

- Run date: 21 July 2026
- Runtime: Ollama 0.31.1
- Model: `qwen2.5:7b-instruct` (Qwen2, 7.6B, Q4_K_M)
- Model digest: `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e`
- Settings: temperature 0, seed 42, JSON mode, maximum 1,800 generated tokens
- Dataset: three synthetic English plain-text documents, 23 gold facts, three gold conflicts
- Dataset hash: `fa48159815eea77be3322f7a2faeecc6a2dc0232776754bbb0d56e877115dff8`

## Results

| Prompt | Precision | Recall | Numeric | Citations | Unsupported | Conflicts | Gate |
|---|---:|---:|---:|---:|---:|---:|---|
| v1 baseline | 0.238 | 0.217 | 0.000 | 0.000 | 0.762 | 0.000 | fail |
| v2 evidence-first | 0.955 | 0.913 | 0.955 | 0.955 | 0.045 | 0.333 | fail |
| v3 line-ledger | 0.864 | 0.826 | 0.818 | 0.818 | 0.136 | 0.000 | fail |
| v4 targeted conflict audit | 0.727 | 0.696 | 0.727 | 0.727 | 0.273 | 0.000 | fail |

Lower is better only for unsupported-claim rate. All other metrics are higher-is-better.

## Interpretation

`v2` is the best checked prompt. Relative to `v1`, it improved precision by 0.716, recall by
0.696, numeric accuracy by 0.955, and citation validity by 0.955 while reducing the unsupported-
claim rate by 0.716. It produced schema-valid output for every case and passed the highway case.

The dataset gate still failed because `v2` recovered only one of three conflicts. It omitted the
superseded rail total and failed to align the unapproved supplier estimate to the same metric as the
approved grid budget. Those are material analytical omissions.

The later revisions were retained rather than hidden. `v3` and `v4` regressed fact extraction and
did not improve conflict recall. This demonstrates why prompt changes need the same treatment as
code changes: versioned inputs, fixed evaluation data, explicit gates, and rejection of regressions.
No prompt in this experiment is approved for production use.

## Reproducibility evidence

Each version directory contains:

- the parsed prediction for every document;
- the raw model response before validation;
- a manifest with prompt/output-contract hash, dataset hash, runtime, model name, and failures;
- JSON and Markdown evaluations with dataset and case-level metrics.

The exact comparisons are in `v1_to_v2.md`, `v2_to_v3.md`, and `v2_to_v4.md`. Results apply only to
this compact synthetic set and exact local model build. They are not claims about client documents,
large-scale retrieval, financial-advice quality, or production accuracy.
