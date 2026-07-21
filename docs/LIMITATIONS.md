# Limitations and responsible use

This repository is a bounded engineering demonstration, not financial advice and not a production
document-analysis system.

## Dataset limits

- The three documents, 23 gold facts, and three conflicts are synthetic and written in English.
- The documents are short plain-text excerpts, not complete statements, engineering appendices,
  scanned PDFs, spreadsheets, or data rooms.
- Gold labels were authored for this project and have not been independently adjudicated by
  infrastructure-finance specialists.
- Canonical metric matching is exact; valid synonyms can be scored as wrong.

## Model and evaluation limits

- Local-model results apply only to the recorded model build, prompt, data hash, and settings.
- A deterministic seed reduces sampling variance but does not guarantee identical behavior across
  hardware, runtimes, model revisions, or Ollama versions.
- The evaluator checks source-line overlap; it does not prove that every cited line logically
  entails every word of a summary or note.
- Period strings are retained but not automatically scored for semantic equivalence; they require
  human review.
- The tests do not cover adversarial prompt injection, multilingual sources, OCR corruption,
  retrieval over large collections, privacy controls, or concurrent production load.

## Required controls for real use

A real engagement would require licensed source handling, access control, audit logging, data
retention rules, independent gold-label review, larger representative holdout sets, table and OCR
testing, security review, and sign-off by qualified financial analysts. Model output should remain
an aid to source interrogation—not the authority for a pricing, acquisition, or capital-allocation
decision.
