from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from infra_financial_eval.documents import SourceDocument
from infra_financial_eval.models import (
    EconomicFact,
    ExtractionCase,
    PromptDefinition,
)
from infra_financial_eval.parsing import OutputContractError, parse_extraction
from infra_financial_eval.prompts import load_prompt, render_messages
from infra_financial_eval.providers import OllamaProvider, ProviderError, RecordedProvider


def _prediction_payload() -> dict[str, object]:
    return {
        "document_id": "sample-project",
        "prompt_version": "v2",
        "facts": [
            {
                "metric": "total_capital_budget",
                "value": 10,
                "unit": " EUR_MILLION ",
                "currency": "eur",
                "period": "board approval",
                "status": "approved",
                "evidence_line_ids": ["sample-project:L001"],
                "note": "Current value.",
            }
        ],
        "conflicts": [],
        "summary": "The board approved the budget.",
        "limitations": [],
    }


def test_economic_fact_normalizes_unit_and_currency() -> None:
    fact = EconomicFact.model_validate(_prediction_payload()["facts"][0])  # type: ignore[index]
    assert fact.unit == "eur_million"
    assert fact.currency == "EUR"
    assert fact.value == Decimal("10")


def test_economic_fact_rejects_duplicate_evidence() -> None:
    payload = _prediction_payload()["facts"][0]  # type: ignore[index]
    payload["evidence_line_ids"] = ["sample-project:L001", "sample-project:L001"]  # type: ignore[index]
    with pytest.raises(ValidationError, match="must be unique"):
        EconomicFact.model_validate(payload)


def test_load_and_render_prompt(tmp_path: Path, source_document: SourceDocument) -> None:
    path = tmp_path / "prompt.json"
    path.write_text(
        json.dumps(
            {
                "version": "v2",
                "name": "Test prompt",
                "system_instructions": "Use only the source and return grounded facts.",
                "task_instructions": "Extract each relevant value and cite the supporting line.",
            }
        ),
        encoding="utf-8",
    )
    prompt = load_prompt(path)
    case = ExtractionCase(
        document_id="sample-project",
        question="Extract the approved budget and supporting evidence.",
    )

    system, user = render_messages(prompt, case, source_document)

    assert system["role"] == "system"
    assert "Prompt version: v2" in user["content"]
    assert "[sample-project:L001]" in user["content"]
    assert "Do not wrap the JSON" in user["content"]


def test_render_rejects_mismatched_case(source_document: SourceDocument) -> None:
    prompt = PromptDefinition(
        version="v1",
        name="Prompt",
        system_instructions="Read the supplied source very carefully.",
        task_instructions="Extract the requested facts with exact citations.",
    )
    case = ExtractionCase(document_id="other", question="Extract all relevant financial facts.")
    with pytest.raises(ValueError, match="do not match"):
        render_messages(prompt, case, source_document)


@pytest.mark.parametrize("fenced", [False, True])
def test_parse_extraction_accepts_valid_json(fenced: bool) -> None:
    raw = json.dumps(_prediction_payload())
    if fenced:
        raw = f"```json\n{raw}\n```"
    result = parse_extraction(
        raw,
        expected_document_id="sample-project",
        expected_prompt_version="v2",
    )
    assert result.facts[0].value == Decimal("10")


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("invalid_json", "JSON/schema"),
        ("wrong_document", "document ID"),
        ("wrong_version", "prompt version"),
    ],
)
def test_parse_extraction_rejects_invalid_output(mutation: str, message: str) -> None:
    payload = _prediction_payload()
    if mutation == "invalid_json":
        raw = "not-json"
    else:
        payload["document_id" if mutation == "wrong_document" else "prompt_version"] = (
            "other" if mutation == "wrong_document" else "v1"
        )
        raw = json.dumps(payload)
    with pytest.raises(OutputContractError, match=message):
        parse_extraction(
            raw,
            expected_document_id="sample-project",
            expected_prompt_version="v2",
        )


def test_recorded_provider_and_ollama_configuration() -> None:
    provider = RecordedProvider(response="{}", name="fixture")
    assert provider.model_name == "fixture"
    assert provider.generate([{"role": "user", "content": "test"}]) == "{}"
    with pytest.raises(ProviderError, match="at least one"):
        provider.generate([])

    assert OllamaProvider().model_name == "qwen2.5:7b-instruct"
    with pytest.raises(ValueError, match="absolute HTTP"):
        OllamaProvider(base_url="localhost:11434")
    with pytest.raises(ValueError, match="model is required"):
        OllamaProvider(model=" ")
    with pytest.raises(ValueError, match="positive"):
        OllamaProvider(timeout_seconds=0)
