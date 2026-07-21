# Prompt version comparison

Baseline: `v1`
Candidate: `v2`

| Metric | Baseline | Candidate | Delta |
|---|---:|---:|---:|
| fact precision | 0.238 | 0.955 | +0.716 |
| fact recall | 0.217 | 0.913 | +0.696 |
| numeric accuracy | 0.000 | 0.955 | +0.955 |
| citation validity | 0.000 | 0.955 | +0.955 |
| unsupported claim rate | 0.762 | 0.045 | -0.716 |
| conflict recall | 0.000 | 0.333 | +0.333 |

This comparison is measured on the checked synthetic document set. It is not a claim of
production accuracy or statistical generalization to client documents.
