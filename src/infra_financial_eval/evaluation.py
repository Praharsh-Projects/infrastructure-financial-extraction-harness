from __future__ import annotations

from collections import Counter
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .documents import SourceDocument
from .models import EconomicFact, ExtractionCase, ExtractionResult, ValueConflict


class CaseEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_id: str
    schema_valid: bool
    expected_facts: int
    predicted_facts: int
    matched_fact_identities: int
    numerically_correct_facts: int
    valid_fact_citations: int
    unsupported_facts: int
    expected_conflicts: int
    matched_conflicts: int
    fact_precision: float
    fact_recall: float
    numeric_accuracy: float
    citation_validity: float
    unsupported_claim_rate: float
    conflict_recall: float
    passed: bool
    errors: tuple[str, ...]


class DatasetEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompt_version: str
    case_count: int
    schema_valid_cases: int
    fact_precision: float
    fact_recall: float
    numeric_accuracy: float
    citation_validity: float
    unsupported_claim_rate: float
    conflict_recall: float
    quality_gate: str
    cases: tuple[CaseEvaluation, ...]


def _safe_ratio(numerator: int, denominator: int, *, empty: float = 0.0) -> float:
    return numerator / denominator if denominator else empty


def _identity(fact: EconomicFact) -> tuple[str, str]:
    return fact.metric, fact.status


def _numeric_signature(fact: EconomicFact) -> tuple[str, str, str, str, str]:
    return (
        fact.metric,
        fact.status,
        str(fact.value.normalize()),
        fact.unit,
        fact.currency or "",
    )


def _conflict_matches(prediction: ValueConflict, expected: ValueConflict) -> bool:
    if prediction.metric != expected.metric:
        return False
    predicted_values = Counter(str(value.normalize()) for value in prediction.values)
    expected_values = Counter(str(value.normalize()) for value in expected.values)
    evidence_overlap = len(set(prediction.evidence_line_ids) & set(expected.evidence_line_ids))
    return (
        predicted_values == expected_values
        and evidence_overlap >= 2
        and prediction.governing_value == expected.governing_value
    )


def evaluate_case(
    document: SourceDocument,
    expected: ExtractionResult,
    prediction: ExtractionResult | None,
    *,
    error: str | None = None,
) -> CaseEvaluation:
    errors: list[str] = [error] if error else []
    if prediction is None:
        return CaseEvaluation(
            document_id=document.document_id,
            schema_valid=False,
            expected_facts=len(expected.facts),
            predicted_facts=0,
            matched_fact_identities=0,
            numerically_correct_facts=0,
            valid_fact_citations=0,
            unsupported_facts=0,
            expected_conflicts=len(expected.conflicts),
            matched_conflicts=0,
            fact_precision=0.0,
            fact_recall=0.0,
            numeric_accuracy=0.0,
            citation_validity=0.0,
            unsupported_claim_rate=0.0,
            conflict_recall=0.0 if expected.conflicts else 1.0,
            passed=False,
            errors=tuple(errors or ["prediction is unavailable"]),
        )

    predicted_identities = Counter(_identity(fact) for fact in prediction.facts)
    expected_identities = Counter(_identity(fact) for fact in expected.facts)
    matched_identities = sum((predicted_identities & expected_identities).values())
    unsupported = sum((predicted_identities - expected_identities).values())

    predicted_numeric = Counter(_numeric_signature(fact) for fact in prediction.facts)
    expected_numeric = Counter(_numeric_signature(fact) for fact in expected.facts)
    numerically_correct = sum((predicted_numeric & expected_numeric).values())

    valid_citations = 0
    for fact in prediction.facts:
        expected_candidates = tuple(
            expected_fact
            for expected_fact in expected.facts
            if _numeric_signature(fact) == _numeric_signature(expected_fact)
        )
        citations_exist = set(fact.evidence_line_ids).issubset(document.line_ids)
        citations_align = any(
            set(fact.evidence_line_ids) & set(expected_fact.evidence_line_ids)
            for expected_fact in expected_candidates
        )
        if citations_exist and citations_align:
            valid_citations += 1

    matched_conflicts = sum(
        1
        for expected_conflict in expected.conflicts
        if any(
            _conflict_matches(predicted, expected_conflict) for predicted in prediction.conflicts
        )
    )

    predicted_count = len(prediction.facts)
    expected_count = len(expected.facts)
    conflict_recall = _safe_ratio(
        matched_conflicts,
        len(expected.conflicts),
        empty=1.0,
    )
    precision = _safe_ratio(matched_identities, predicted_count)
    recall = _safe_ratio(matched_identities, expected_count)
    numeric_accuracy = _safe_ratio(numerically_correct, predicted_count)
    citation_validity = _safe_ratio(valid_citations, predicted_count)
    unsupported_rate = _safe_ratio(unsupported, predicted_count)
    passed = (
        precision >= 0.80
        and recall >= 0.80
        and numeric_accuracy >= 0.80
        and citation_validity >= 0.80
        and unsupported_rate <= 0.20
        and conflict_recall >= 0.80
    )
    return CaseEvaluation(
        document_id=document.document_id,
        schema_valid=True,
        expected_facts=expected_count,
        predicted_facts=predicted_count,
        matched_fact_identities=matched_identities,
        numerically_correct_facts=numerically_correct,
        valid_fact_citations=valid_citations,
        unsupported_facts=unsupported,
        expected_conflicts=len(expected.conflicts),
        matched_conflicts=matched_conflicts,
        fact_precision=precision,
        fact_recall=recall,
        numeric_accuracy=numeric_accuracy,
        citation_validity=citation_validity,
        unsupported_claim_rate=unsupported_rate,
        conflict_recall=conflict_recall,
        passed=passed,
        errors=tuple(errors),
    )


def evaluate_dataset(
    *,
    prompt_version: str,
    cases: tuple[ExtractionCase, ...],
    documents: dict[str, SourceDocument],
    gold_directory: str | Path,
    predictions_directory: str | Path,
) -> DatasetEvaluation:
    gold_root = Path(gold_directory)
    prediction_root = Path(predictions_directory)
    scores: list[CaseEvaluation] = []

    for case in cases:
        document = documents.get(case.document_id)
        if document is None:
            raise ValueError(f"case references missing document: {case.document_id}")
        gold_path = gold_root / f"{case.document_id}.json"
        expected = ExtractionResult.model_validate_json(gold_path.read_text(encoding="utf-8"))
        if expected.document_id != case.document_id or expected.prompt_version != "gold":
            raise ValueError(f"invalid gold record: {gold_path}")

        prediction_path = prediction_root / f"{case.document_id}.json"
        prediction: ExtractionResult | None = None
        prediction_error: str | None = None
        if not prediction_path.is_file():
            prediction_error = "prediction file is missing"
        else:
            try:
                prediction = ExtractionResult.model_validate_json(
                    prediction_path.read_text(encoding="utf-8")
                )
                if prediction.document_id != case.document_id:
                    raise ValueError("prediction document ID mismatch")
                if prediction.prompt_version != prompt_version:
                    raise ValueError("prediction prompt version mismatch")
            except (ValueError, OSError) as exc:
                prediction = None
                prediction_error = str(exc)
        scores.append(evaluate_case(document, expected, prediction, error=prediction_error))

    expected_facts = sum(score.expected_facts for score in scores)
    predicted_facts = sum(score.predicted_facts for score in scores)
    matched_identities = sum(score.matched_fact_identities for score in scores)
    numeric_correct = sum(score.numerically_correct_facts for score in scores)
    valid_citations = sum(score.valid_fact_citations for score in scores)
    unsupported = sum(score.unsupported_facts for score in scores)
    expected_conflicts = sum(score.expected_conflicts for score in scores)
    matched_conflicts = sum(score.matched_conflicts for score in scores)

    precision = _safe_ratio(matched_identities, predicted_facts)
    recall = _safe_ratio(matched_identities, expected_facts)
    numeric_accuracy = _safe_ratio(numeric_correct, predicted_facts)
    citation_validity = _safe_ratio(valid_citations, predicted_facts)
    unsupported_rate = _safe_ratio(unsupported, predicted_facts)
    conflict_recall = _safe_ratio(matched_conflicts, expected_conflicts, empty=1.0)
    schema_valid_cases = sum(score.schema_valid for score in scores)
    quality_gate = (
        "pass"
        if (
            schema_valid_cases == len(scores)
            and precision >= 0.90
            and recall >= 0.90
            and numeric_accuracy >= 0.90
            and citation_validity >= 0.90
            and unsupported_rate <= 0.10
            and conflict_recall >= 0.80
        )
        else "fail"
    )

    return DatasetEvaluation(
        prompt_version=prompt_version,
        case_count=len(scores),
        schema_valid_cases=schema_valid_cases,
        fact_precision=precision,
        fact_recall=recall,
        numeric_accuracy=numeric_accuracy,
        citation_validity=citation_validity,
        unsupported_claim_rate=unsupported_rate,
        conflict_recall=conflict_recall,
        quality_gate=quality_gate,
        cases=tuple(scores),
    )
