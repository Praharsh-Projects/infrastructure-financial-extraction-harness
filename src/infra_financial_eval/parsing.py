from __future__ import annotations

import json

from pydantic import ValidationError

from .models import ExtractionResult


class OutputContractError(ValueError):
    """Raised when a model response cannot satisfy the extraction contract."""


def _remove_markdown_fence(raw: str) -> str:
    value = raw.strip()
    if value.startswith("```") and value.endswith("```"):
        lines = value.splitlines()
        if len(lines) >= 3:
            return "\n".join(lines[1:-1]).strip()
    return value


def parse_extraction(
    raw: str,
    *,
    expected_document_id: str,
    expected_prompt_version: str,
) -> ExtractionResult:
    try:
        payload = json.loads(_remove_markdown_fence(raw))
        result = ExtractionResult.model_validate(payload)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise OutputContractError("model output failed JSON/schema validation") from exc
    if result.document_id != expected_document_id:
        raise OutputContractError("model output document ID does not match the requested document")
    if result.prompt_version != expected_prompt_version:
        raise OutputContractError("model output prompt version does not match the requested prompt")
    return result
