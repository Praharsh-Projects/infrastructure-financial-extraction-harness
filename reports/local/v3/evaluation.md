# Prompt evaluation - v3

- cases: 3
- schema-valid cases: 3
- quality gate: fail

| Metric | Result |
|---|---:|
| fact precision | 0.864 |
| fact recall | 0.826 |
| numeric accuracy | 0.818 |
| citation validity | 0.818 |
| unsupported claim rate | 0.136 |
| conflict recall | 0.000 |

## Cases

| Document | Schema | Precision | Recall | Numeric | Citations | Conflicts | Pass |
|---|---|---:|---:|---:|---:|---:|---|
| north-corridor-rail | yes | 1.000 | 0.875 | 0.857 | 0.857 | 0.000 | no |
| east-grid-connection | yes | 0.875 | 0.875 | 0.875 | 0.875 | 0.000 | no |
| river-link-highway | yes | 0.714 | 0.714 | 0.714 | 0.714 | 0.000 | no |
