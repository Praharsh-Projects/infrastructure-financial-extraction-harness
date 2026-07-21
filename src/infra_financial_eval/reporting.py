from __future__ import annotations

from pathlib import Path

from .evaluation import DatasetEvaluation

METRICS = (
    "fact_precision",
    "fact_recall",
    "numeric_accuracy",
    "citation_validity",
    "unsupported_claim_rate",
    "conflict_recall",
)


def write_evaluation_report(
    evaluation: DatasetEvaluation,
    *,
    json_path: str | Path,
    markdown_path: str | Path,
) -> None:
    json_output = Path(json_path)
    markdown_output = Path(markdown_path)
    json_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(evaluation.model_dump_json(indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Prompt evaluation - {evaluation.prompt_version}",
        "",
        f"- cases: {evaluation.case_count}",
        f"- schema-valid cases: {evaluation.schema_valid_cases}",
        f"- quality gate: {evaluation.quality_gate}",
        "",
        "| Metric | Result |",
        "|---|---:|",
    ]
    lines.extend(
        f"| {metric.replace('_', ' ')} | {getattr(evaluation, metric):.3f} |" for metric in METRICS
    )
    lines.extend(
        [
            "",
            "## Cases",
            "",
            "| Document | Schema | Precision | Recall | Numeric | Citations | Conflicts | Pass |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for case in evaluation.cases:
        lines.append(
            f"| {case.document_id} | {'yes' if case.schema_valid else 'no'} | "
            f"{case.fact_precision:.3f} | {case.fact_recall:.3f} | "
            f"{case.numeric_accuracy:.3f} | {case.citation_validity:.3f} | "
            f"{case.conflict_recall:.3f} | {'yes' if case.passed else 'no'} |"
        )
    markdown_output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_comparison_report(
    baseline: DatasetEvaluation,
    candidate: DatasetEvaluation,
    output_path: str | Path,
) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Prompt version comparison",
        "",
        f"Baseline: `{baseline.prompt_version}`",
        f"Candidate: `{candidate.prompt_version}`",
        "",
        "| Metric | Baseline | Candidate | Delta |",
        "|---|---:|---:|---:|",
    ]
    for metric in METRICS:
        baseline_value = getattr(baseline, metric)
        candidate_value = getattr(candidate, metric)
        lines.append(
            f"| {metric.replace('_', ' ')} | {baseline_value:.3f} | "
            f"{candidate_value:.3f} | {candidate_value - baseline_value:+.3f} |"
        )
    lines.extend(
        [
            "",
            "This comparison is measured on the checked synthetic document set. It is not a "
            "claim of",
            "production accuracy or statistical generalization to client documents.",
        ]
    )
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
