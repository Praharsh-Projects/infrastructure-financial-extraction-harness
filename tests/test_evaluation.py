from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from infra_financial_eval.documents import SourceDocument
from infra_financial_eval.evaluation import evaluate_case, evaluate_dataset
from infra_financial_eval.models import (
    EconomicFact,
    ExtractionCase,
    ExtractionResult,
    ValueConflict,
)


def _as_prediction(expected: ExtractionResult, version: str = "v2") -> ExtractionResult:
    return expected.model_copy(update={"prompt_version": version})


def test_evaluate_case_perfect_prediction_passes(
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    score = evaluate_case(source_document, expected_result, _as_prediction(expected_result))
    assert score.passed
    assert score.fact_precision == 1
    assert score.fact_recall == 1
    assert score.numeric_accuracy == 1
    assert score.citation_validity == 1
    assert score.unsupported_claim_rate == 0
    assert score.conflict_recall == 1


def test_evaluate_case_missing_prediction_fails(
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    score = evaluate_case(source_document, expected_result, None, error="schema error")
    assert not score.schema_valid
    assert not score.passed
    assert score.errors == ("schema error",)
    assert score.predicted_facts == 0


def test_evaluate_case_detects_wrong_number_citation_and_unsupported_fact(
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    wrong = EconomicFact(
        metric="total_capital_budget",
        value=Decimal("11"),
        unit="eur_million",
        currency="EUR",
        period="board approval",
        status="approved",
        evidence_line_ids=("sample-project:L999",),
        note="Wrong value.",
    )
    unsupported = wrong.model_copy(
        update={
            "metric": "internal_rate_of_return",
            "value": Decimal("9"),
            "unit": "percent",
            "currency": None,
            "period": "base case",
            "status": "forecast",
            "evidence_line_ids": ("sample-project:L001",),
        }
    )
    prediction = ExtractionResult(
        document_id="sample-project",
        prompt_version="v2",
        facts=(wrong, unsupported),
        conflicts=(),
        summary="Incorrect output.",
        limitations=(),
    )

    score = evaluate_case(source_document, expected_result, prediction)

    assert score.matched_fact_identities == 1
    assert score.numerically_correct_facts == 0
    assert score.valid_fact_citations == 0
    assert score.unsupported_facts == 1
    assert score.conflict_recall == 0
    assert not score.passed


def test_evaluate_case_counts_repeated_metric_and_status_without_collapsing(
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    duplicate = expected_result.facts[0].model_copy(update={"value": Decimal("12")})
    expanded_expected = expected_result.model_copy(
        update={"facts": (*expected_result.facts, duplicate)}
    )
    score = evaluate_case(source_document, expanded_expected, _as_prediction(expected_result))
    assert score.matched_fact_identities == 2
    assert score.expected_facts == 3
    assert score.fact_recall == pytest.approx(2 / 3)


def test_conflict_requires_values_and_two_evidence_lines(
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    wrong_conflict = ValueConflict(
        metric="total_capital_budget",
        values=(Decimal("8"), Decimal("10")),
        evidence_line_ids=("sample-project:L001", "sample-project:L999"),
        governing_value=Decimal("10"),
        resolution="Insufficient evidence overlap.",
    )
    prediction = _as_prediction(expected_result).model_copy(update={"conflicts": (wrong_conflict,)})
    score = evaluate_case(source_document, expected_result, prediction)
    assert score.conflict_recall == 0
    assert not score.passed


def _write_dataset(
    tmp_path: Path,
    source_document: SourceDocument,
    expected_result: ExtractionResult,
    prediction: ExtractionResult | None,
) -> tuple[tuple[ExtractionCase, ...], dict[str, SourceDocument], Path, Path]:
    gold = tmp_path / "gold"
    predictions = tmp_path / "predictions"
    gold.mkdir()
    predictions.mkdir()
    (gold / "sample-project.json").write_text(expected_result.model_dump_json(), encoding="utf-8")
    if prediction is not None:
        (predictions / "sample-project.json").write_text(
            prediction.model_dump_json(), encoding="utf-8"
        )
    cases = (
        ExtractionCase(
            document_id="sample-project",
            question="Extract the approved and superseded capital budget values.",
        ),
    )
    return cases, {source_document.document_id: source_document}, gold, predictions


def test_evaluate_dataset_passes_perfect_predictions(
    tmp_path: Path,
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    cases, documents, gold, predictions = _write_dataset(
        tmp_path, source_document, expected_result, _as_prediction(expected_result)
    )
    result = evaluate_dataset(
        prompt_version="v2",
        cases=cases,
        documents=documents,
        gold_directory=gold,
        predictions_directory=predictions,
    )
    assert result.quality_gate == "pass"
    assert result.schema_valid_cases == 1


@pytest.mark.parametrize("mode", ["missing", "wrong_version", "invalid_json"])
def test_evaluate_dataset_handles_unusable_prediction(
    tmp_path: Path,
    source_document: SourceDocument,
    expected_result: ExtractionResult,
    mode: str,
) -> None:
    prediction = None if mode == "missing" else _as_prediction(expected_result)
    cases, documents, gold, predictions = _write_dataset(
        tmp_path, source_document, expected_result, prediction
    )
    prediction_path = predictions / "sample-project.json"
    if mode == "wrong_version":
        prediction_path.write_text(
            _as_prediction(expected_result, "v1").model_dump_json(), encoding="utf-8"
        )
    elif mode == "invalid_json":
        prediction_path.write_text("not-json", encoding="utf-8")

    result = evaluate_dataset(
        prompt_version="v2",
        cases=cases,
        documents=documents,
        gold_directory=gold,
        predictions_directory=predictions,
    )
    assert result.quality_gate == "fail"
    assert result.schema_valid_cases == 0


def test_evaluate_dataset_rejects_missing_document_or_bad_gold(
    tmp_path: Path,
    source_document: SourceDocument,
    expected_result: ExtractionResult,
) -> None:
    cases, documents, gold, predictions = _write_dataset(
        tmp_path, source_document, expected_result, _as_prediction(expected_result)
    )
    with pytest.raises(ValueError, match="missing document"):
        evaluate_dataset(
            prompt_version="v2",
            cases=cases,
            documents={},
            gold_directory=gold,
            predictions_directory=predictions,
        )

    bad_gold = expected_result.model_copy(update={"prompt_version": "v1"})
    (gold / "sample-project.json").write_text(bad_gold.model_dump_json(), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid gold"):
        evaluate_dataset(
            prompt_version="v2",
            cases=cases,
            documents=documents,
            gold_directory=gold,
            predictions_directory=predictions,
        )
