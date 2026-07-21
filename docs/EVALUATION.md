# Evaluation method

## Unit of evaluation

One case joins a source document, an analytical request, a gold extraction, and a model prediction.
Blank source lines are removed and the remaining lines receive stable IDs such as
`north-corridor-rail:L003`.

## Metrics

| Metric | Definition |
|---|---|
| Fact precision | Matched `(metric, status)` identities divided by predicted facts |
| Fact recall | Matched identities divided by expected facts |
| Numeric accuracy | Exact metric, status, decimal value, normalized unit, and currency matches divided by predicted facts |
| Citation validity | Numerically correct predicted facts citing an existing line that overlaps gold evidence, divided by predicted facts |
| Unsupported-claim rate | Predicted identities absent from gold, divided by predicted facts |
| Conflict recall | Expected conflicts recovered with the same metric, values, governing value, and at least two overlapping evidence lines |

Dataset scores are micro-averaged across facts, so documents with more expected facts contribute
proportionally. Schema-invalid or missing predictions remain visible as failed cases.

## Why period and status matter

Two values can share a metric and both be correct while describing different scenarios. Counter-
based matching preserves repeated facts such as separate base and downside NPVs. Status remains a
scored part of identity: EUR 192 million is a supplier estimate, not an approved grid budget.
Periods are retained for analyst review, but exact period-string matching is intentionally excluded
because equivalent date wording would otherwise create false negatives.

## Quality gate

The gate requires every case to be schema-valid, at least 0.90 precision, recall, numeric accuracy,
and citation validity, no more than 0.10 unsupported claims, and at least 0.80 conflict recall.
These thresholds are project acceptance criteria for this synthetic set, not an industry benchmark.

## Interpretation

A high score means the checked output matches this finite gold set under these exact settings. It
does not measure semantic equivalence outside the canonical dictionary, correctness of the gold
labels, robustness to prompt injection, long-document retrieval, table understanding, OCR noise,
or performance in another language. Human source review remains the final control.
