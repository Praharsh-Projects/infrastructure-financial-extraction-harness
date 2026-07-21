from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from .documents import SourceDocument
from .models import ExtractionCase, PromptDefinition


class ChatMessage(TypedDict):
    role: str
    content: str


OUTPUT_CONTRACT = """Return one JSON object with exactly these keys:
{
  "document_id": "string",
  "prompt_version": "string",
  "facts": [
    {
      "metric": "canonical_snake_case_name",
      "value": 0,
      "unit": "eur|percent|mw|gw|years|vehicles_per_day|other",
      "currency": "EUR or null",
      "period": "explicit period or basis",
      "status": "actual|approved|committed|forecast|assumption|estimate|superseded",
      "evidence_line_ids": ["document-id:L001"],
      "note": "short qualification or null"
    }
  ],
  "conflicts": [
    {
      "metric": "canonical_snake_case_name",
      "values": [0, 0],
      "evidence_line_ids": ["document-id:L001", "document-id:L002"],
      "governing_value": 0,
      "resolution": "which value governs and why"
    }
  ],
  "summary": "source-grounded analytical summary",
  "limitations": ["missing or ambiguous information"]
}
Set governing_value to a number only when the source designates a governing value; otherwise use
null. A note may be a short string or null.
Do not wrap the JSON in Markdown fences."""


def load_prompt(path: str | Path) -> PromptDefinition:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return PromptDefinition.model_validate(payload)


def render_messages(
    prompt: PromptDefinition,
    case: ExtractionCase,
    document: SourceDocument,
) -> tuple[ChatMessage, ChatMessage]:
    if case.document_id != document.document_id:
        raise ValueError("case and document IDs do not match")
    system = ChatMessage(role="system", content=prompt.system_instructions)
    user = ChatMessage(
        role="user",
        content=(
            f"Prompt version: {prompt.version}\n"
            f"Document ID: {document.document_id}\n\n"
            f"Analytical request:\n{case.question}\n\n"
            f"Task instructions:\n{prompt.task_instructions}\n\n"
            f"Output contract:\n{OUTPUT_CONTRACT}\n\n"
            f"Numbered source document:\n{document.render_numbered()}"
        ),
    )
    return system, user
