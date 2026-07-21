# Prompt evaluation - v2

- cases: 3
- schema-valid cases: 3
- quality gate: fail

| Metric | Result |
|---|---:|
| fact precision | 0.955 |
| fact recall | 0.913 |
| numeric accuracy | 0.955 |
| citation validity | 0.955 |
| unsupported claim rate | 0.045 |
| conflict recall | 0.333 |

## Cases

| Document | Schema | Precision | Recall | Numeric | Citations | Conflicts | Pass |
|---|---|---:|---:|---:|---:|---:|---|
| north-corridor-rail | yes | 1.000 | 0.875 | 1.000 | 1.000 | 0.000 | no |
| east-grid-connection | yes | 0.875 | 0.875 | 0.875 | 0.875 | 0.000 | no |
| river-link-highway | yes | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | yes |
