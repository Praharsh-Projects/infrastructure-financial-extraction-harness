# Prompt development method

## Objective

The prompt must extract the economic record stated in a document, not produce the most persuasive
or complete-sounding answer. A correct output keeps values tied to their source lines and preserves
the distinctions an analyst would need when challenging a capital-allocation narrative.

## Versioning

Prompt files are immutable experiment inputs. Each has a machine-readable version and is hashed in
the run manifest.

- `v1_baseline.json` asks generally for relevant financial facts, citations, conflicts, and
  limitations.
- `v2_evidence_first.json` adds an explicit closed-source boundary, canonical metrics, status
  definitions, unit and period preservation, no-derivation instructions, conflict resolution, and
  a final validation checklist.
- `v3_line_ledger.json` responds to observed omissions and unsafe conflict resolution by requiring a
  line-by-line value ledger, same-metric grouping, explicit governing values, and no arbitrary
  choice between competing assumptions.
- `v4_targeted_conflict_audit.json` returns to the stronger `v2` structure and adds only a mandatory
  audit for superseded totals, unapproved competing estimates, and conflicting assumptions. This
  tests whether a focused correction is more reliable than the broader `v3` instruction set.

The candidate was written after reviewing the failure modes represented by the test set—not after
editing model outputs by hand. Both versions use the same output contract, source documents,
questions, deterministic model settings, and gold records.

## Analytical controls

The evidence-first prompt encodes six controls:

1. **Closed source:** no outside knowledge or invented completion.
2. **Status separation:** actual, approved, committed, forecast, assumption, estimate, and
   superseded values are not interchangeable.
3. **No derived values:** an extractor cannot silently turn arithmetic into a source fact.
4. **Exact evidence:** every fact cites a stable numbered source line.
5. **Conflict retention:** competing figures remain visible, with a source-based resolution only
   when the document supplies one.
6. **Output audit:** the model checks IDs, schema, signs, scales, periods, statuses, and claims before
   returning JSON.

## Review process

1. Normalize each source into non-empty numbered lines.
2. Write a focused analytical question and a manually specified gold extraction.
3. Render the prompt and source to inspect the exact model input.
4. Run every prompt version with the same model and deterministic settings.
5. Retain raw output, parsed predictions, hashes, runtime, and errors.
6. Score outputs automatically and inspect disagreements against the original lines.
7. Change a prompt only when a documented failure mode justifies the change.

The gold records are code-reviewed test artifacts, not model-generated labels. For a real client
workflow, at least two qualified reviewers should adjudicate ambiguous economic concepts and a
separate holdout set should be used before deployment.
