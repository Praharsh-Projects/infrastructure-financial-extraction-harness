# Infrastructure Financial Extraction Harness

A small, reproducible prompt-engineering project for testing whether a language model can
extract economic facts from infrastructure documents without losing the value, unit, period,
status, or supporting evidence.

The harness turns source-vs-model review into explicit checks. It scores fact identity, numeric
accuracy, exact-line citation validity, unsupported claims, schema compliance, and recognition of
competing values. It is designed for analytical QA, not for autonomous investment decisions.

## What is included

- four versioned prompt definitions: a general baseline (`v1`), an evidence-first candidate
  (`v2`), a line-ledger experiment (`v3`), and a targeted conflict audit (`v4`);
- three compact synthetic documents covering rail, grid, and highway economics;
- manually specified gold records with 23 facts and three value conflicts;
- a strict Pydantic output contract and JSON parser;
- a local Ollama runner with deterministic sampling settings;
- dataset-level and case-level evaluation reports;
- tests for parsing, grounding, scoring, provider failures, reports, and the CLI;
- CI quality gates for formatting, linting, typing, and coverage.

The synthetic cases deliberately distinguish actual, approved, committed, forecast, assumption,
estimate, and superseded figures. They also contain negative values, included contingency,
unawarded funding, and competing assumptions—details that a plausible summary can easily blur.

## Checked experiment

On the included 23-fact synthetic set, the best checked prompt (`v2`) reached 0.955 fact precision,
0.913 recall, 0.955 numeric accuracy, and 0.955 citation validity, with a 0.045 unsupported-claim
rate. It still failed the project gate because conflict recall was 0.333. Two later prompt revisions
also failed and regressed overall extraction quality, so `v2` remains the best candidate and none is
approved for production use. See the [full experiment record](reports/local/EXPERIMENT.md), raw
responses, manifests, and case-level reports.

## Architecture

```mermaid
flowchart LR
    A["Numbered source documents"] --> C["Versioned prompt renderer"]
    B["Analytical questions"] --> C
    C --> D["Local Ollama model"]
    D --> E["Strict JSON and schema parser"]
    E --> F["Source and gold evaluator"]
    G["Manually specified gold facts"] --> F
    F --> H["JSON, Markdown, and comparison reports"]
```

## Quick start

Requirements: Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --all-extras --locked
uv run ruff check .
uv run mypy src
uv run pytest --cov
```

Render the exact messages without calling a model:

```bash
uv run infra-financial-eval render \
  --prompt prompts/v2_evidence_first.json \
  --document-id north-corridor-rail
```

## Run a local model

Start Ollama and make sure the configured model is available. The checked experiment uses
`qwen2.5:7b-instruct`, temperature `0`, seed `42`, and JSON mode.

```bash
uv run infra-financial-eval run \
  --prompt prompts/v2_evidence_first.json \
  --output reports/local/v2/predictions

uv run infra-financial-eval evaluate \
  --prompt-version v2 \
  --predictions reports/local/v2/predictions \
  --report-json reports/local/v2/evaluation.json \
  --report-md reports/local/v2/evaluation.md
```

The evaluator intentionally exits non-zero when its dataset quality gate fails. That makes a
failed prompt experiment visible in automation instead of hiding it behind a generated report.

Compare two completed runs:

```bash
uv run infra-financial-eval compare \
  --baseline reports/local/v1/evaluation.json \
  --candidate reports/local/v2/evaluation.json \
  --output reports/local/comparison.md
```

## Evaluation contract

The dataset gate passes only when all cases satisfy the schema and aggregate results meet:

| Metric | Gate |
|---|---:|
| Fact precision | at least 0.90 |
| Fact recall | at least 0.90 |
| Numeric accuracy | at least 0.90 |
| Citation validity | at least 0.90 |
| Unsupported-claim rate | at most 0.10 |
| Conflict recall | at least 0.80 |

Fact identity is the tuple `(metric, status)`. Numeric correctness additionally requires the exact
decimal value, unit, and currency. A citation is valid only when the line exists, overlaps the
expected evidence, and supports a numerically correct fact. Periods remain in the record for human
review but are not string-matched because equivalent date and scenario wording is not reliably
captured by exact comparison. This is deliberately stricter than checking whether a model produced
fluent JSON.

## Reproducibility and scope

Each run records the prompt hash, dataset hash, model name, timestamp, elapsed time, and failures.
Raw model text is retained alongside parsed predictions. The checked reports document the exact
local model build used in the experiment.

All documents and answers in this repository are synthetic and compact. Results do not establish
accuracy on confidential client files, large document collections, Italian-language documents,
tables, OCR output, or production workflows. A human analyst must validate any real financial
interpretation. See [limitations](docs/LIMITATIONS.md) and the
[evaluation method](docs/EVALUATION.md) for details.

## Repository map

```text
data/documents/       synthetic source documents
data/gold/            manually specified expected extractions
prompts/              immutable prompt versions
reports/local/        checked local-model outputs and measurements
src/                   parser, runner, evaluator, reporting, and CLI
tests/                 deterministic automated tests
docs/                  method, field definitions, and limitations
```

## License

MIT. The synthetic documents do not represent a real company, transaction, or client engagement.
