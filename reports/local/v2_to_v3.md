# Prompt version comparison

Baseline: `v2`
Candidate: `v3`

| Metric | Baseline | Candidate | Delta |
|---|---:|---:|---:|
| fact precision | 0.955 | 0.864 | -0.091 |
| fact recall | 0.913 | 0.826 | -0.087 |
| numeric accuracy | 0.955 | 0.818 | -0.136 |
| citation validity | 0.955 | 0.818 | -0.136 |
| unsupported claim rate | 0.045 | 0.136 | +0.091 |
| conflict recall | 0.333 | 0.000 | -0.333 |

This comparison is measured on the checked synthetic document set. It is not a claim of
production accuracy or statistical generalization to client documents.
