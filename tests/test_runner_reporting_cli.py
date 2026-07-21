from __future__ import annotations

import json
from pathlib import Path

import pytest

from infra_financial_eval.cli import main
from infra_financial_eval.documents import load_cases, load_documents
from infra_financial_eval.evaluation import DatasetEvaluation, evaluate_dataset
from infra_financial_eval.models import ExtractionResult
from infra_financial_eval.providers import RecordedProvider
from infra_financial_eval.reporting import write_comparison_report, write_evaluation_report
from infra_financial_eval.runner import run_prompt_dataset

ROOT = Path(__file__).parents[1]


def _single_case_fixture(tmp_path: Path) -> tuple[Path, Path, Path, ExtractionResult]:
    documents = tmp_path / "documents"
    gold = tmp_path / "gold"
    documents.mkdir()
    gold.mkdir()
    (documents / "sample-project.txt").write_text(
        "The board approved a total capital budget of EUR 10 million.\n",
        encoding="utf-8",
    )
    cases = tmp_path / "cases.json"
    cases.write_text(
        json.dumps(
            [
                {
                    "document_id": "sample-project",
                    "question": "Extract the approved total capital budget with evidence.",
                }
            ]
        ),
        encoding="utf-8",
    )
    result = ExtractionResult.model_validate(
        {
            "document_id": "sample-project",
            "prompt_version": "v2",
            "facts": [
                {
                    "metric": "total_capital_budget",
                    "value": 10,
                    "unit": "eur_million",
                    "currency": "EUR",
                    "period": "board approval",
                    "status": "approved",
                    "evidence_line_ids": ["sample-project:L001"],
                    "note": "Approved value.",
                }
            ],
            "conflicts": [],
            "summary": "The approved budget is EUR 10 million.",
            "limitations": [],
        }
    )
    (gold / "sample-project.json").write_text(
        result.model_copy(update={"prompt_version": "gold"}).model_dump_json(),
        encoding="utf-8",
    )
    return documents, cases, gold, result


def test_run_prompt_dataset_writes_prediction_raw_and_manifest(tmp_path: Path) -> None:
    documents, cases, _, result = _single_case_fixture(tmp_path)
    output = tmp_path / "output"
    manifest = run_prompt_dataset(
        provider=RecordedProvider(result.model_dump_json()),
        prompt_path=ROOT / "prompts/v2_evidence_first.json",
        cases_path=cases,
        documents_directory=documents,
        output_directory=output,
    )
    assert manifest["successful_cases"] == 1
    assert manifest["failed_cases"] == 0
    assert len(str(manifest["prompt_sha256"])) == 64
    assert (output / "sample-project.json").is_file()
    assert (output / "raw/sample-project.txt").is_file()
    assert json.loads((output / "manifest.json").read_text())["model"] == "recorded-test-provider"


def test_run_prompt_dataset_records_parse_failure_and_missing_document(tmp_path: Path) -> None:
    documents, cases, _, _ = _single_case_fixture(tmp_path)
    output = tmp_path / "output"
    manifest = run_prompt_dataset(
        provider=RecordedProvider("not-json"),
        prompt_path=ROOT / "prompts/v2_evidence_first.json",
        cases_path=cases,
        documents_directory=documents,
        output_directory=output,
    )
    assert manifest["failed_cases"] == 1

    (documents / "sample-project.txt").unlink()
    (documents / "different.txt").write_text("Different document.\n", encoding="utf-8")
    missing_manifest = run_prompt_dataset(
        provider=RecordedProvider("{}"),
        prompt_path=ROOT / "prompts/v2_evidence_first.json",
        cases_path=cases,
        documents_directory=documents,
        output_directory=tmp_path / "missing-output",
    )
    assert missing_manifest["failures"] == [
        {"document_id": "sample-project", "error": "document is missing"}
    ]


def test_reporting_writes_machine_and_human_readable_outputs(tmp_path: Path) -> None:
    documents, cases_path, gold, result = _single_case_fixture(tmp_path)
    predictions = tmp_path / "predictions"
    predictions.mkdir()
    (predictions / "sample-project.json").write_text(result.model_dump_json(), encoding="utf-8")
    evaluation = evaluate_dataset(
        prompt_version="v2",
        cases=load_cases(cases_path),
        documents=load_documents(documents),
        gold_directory=gold,
        predictions_directory=predictions,
    )
    report_json = tmp_path / "report.json"
    report_md = tmp_path / "report.md"
    write_evaluation_report(evaluation, json_path=report_json, markdown_path=report_md)
    assert DatasetEvaluation.model_validate_json(report_json.read_text()).quality_gate == "pass"
    assert "| fact precision | 1.000 |" in report_md.read_text()

    comparison = tmp_path / "comparison.md"
    write_comparison_report(evaluation, evaluation, comparison)
    assert "| fact precision | 1.000 | 1.000 | +0.000 |" in comparison.read_text()
    assert "not a claim of" in comparison.read_text()


def test_cli_render_evaluate_and_compare(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    documents, cases, gold, result = _single_case_fixture(tmp_path)
    assert (
        main(
            [
                "render",
                "--prompt",
                str(ROOT / "prompts/v2_evidence_first.json"),
                "--cases",
                str(cases),
                "--documents",
                str(documents),
                "--document-id",
                "sample-project",
            ]
        )
        == 0
    )
    assert "Prompt version: v2" in capsys.readouterr().out

    predictions = tmp_path / "predictions"
    predictions.mkdir()
    (predictions / "sample-project.json").write_text(result.model_dump_json(), encoding="utf-8")
    report_json = tmp_path / "report.json"
    report_md = tmp_path / "report.md"
    evaluate_args = [
        "evaluate",
        "--prompt-version",
        "v2",
        "--predictions",
        str(predictions),
        "--cases",
        str(cases),
        "--documents",
        str(documents),
        "--gold",
        str(gold),
        "--report-json",
        str(report_json),
        "--report-md",
        str(report_md),
    ]
    assert main(evaluate_args) == 0

    comparison = tmp_path / "comparison.md"
    assert (
        main(
            [
                "compare",
                "--baseline",
                str(report_json),
                "--candidate",
                str(report_json),
                "--output",
                str(comparison),
            ]
        )
        == 0
    )
    assert comparison.is_file()


def test_cli_unknown_document_exits(tmp_path: Path) -> None:
    documents, cases, _, _ = _single_case_fixture(tmp_path)
    with pytest.raises(SystemExit, match="unknown document ID"):
        main(
            [
                "render",
                "--prompt",
                str(ROOT / "prompts/v2_evidence_first.json"),
                "--cases",
                str(cases),
                "--documents",
                str(documents),
                "--document-id",
                "missing",
            ]
        )
