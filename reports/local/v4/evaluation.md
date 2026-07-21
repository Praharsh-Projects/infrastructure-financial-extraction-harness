# Prompt evaluation - v4

- cases: 3
- schema-valid cases: 3
- quality gate: fail

| Metric | Result |
|---|---:|
| fact precision | 0.727 |
| fact recall | 0.696 |
| numeric accuracy | 0.727 |
| citation validity | 0.727 |
| unsupported claim rate | 0.273 |
| conflict recall | 0.000 |

## Cases

| Document | Schema | Precision | Recall | Numeric | Citations | Conflicts | Pass |
|---|---|---:|---:|---:|---:|---:|---|
| north-corridor-rail | yes | 0.571 | 0.500 | 0.571 | 0.571 | 0.000 | no |
| east-grid-connection | yes | 0.875 | 0.875 | 0.875 | 0.875 | 0.000 | no |
| river-link-highway | yes | 0.714 | 0.714 | 0.714 | 0.714 | 0.000 | no |
