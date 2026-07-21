# Prompt version comparison

Baseline: `v2`
Candidate: `v4`

| Metric | Baseline | Candidate | Delta |
|---|---:|---:|---:|
| fact precision | 0.955 | 0.727 | -0.227 |
| fact recall | 0.913 | 0.696 | -0.217 |
| numeric accuracy | 0.955 | 0.727 | -0.227 |
| citation validity | 0.955 | 0.727 | -0.227 |
| unsupported claim rate | 0.045 | 0.273 | +0.227 |
| conflict recall | 0.333 | 0.000 | -0.333 |

This comparison is measured on the checked synthetic document set. It is not a claim of
production accuracy or statistical generalization to client documents.
