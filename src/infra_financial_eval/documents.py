from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import TypeAdapter

from .models import ExtractionCase


@dataclass(frozen=True, slots=True)
class SourceLine:
    line_id: str
    text: str


@dataclass(frozen=True, slots=True)
class SourceDocument:
    document_id: str
    lines: tuple[SourceLine, ...]

    @property
    def line_ids(self) -> frozenset[str]:
        return frozenset(line.line_id for line in self.lines)

    def render_numbered(self) -> str:
        return "\n".join(f"[{line.line_id}] {line.text}" for line in self.lines)


def _normalize_line(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip())


def load_document(path: str | Path) -> SourceDocument:
    source_path = Path(path)
    if not source_path.is_file():
        raise FileNotFoundError(f"document does not exist: {source_path}")
    document_id = source_path.stem.lower().replace(" ", "-")
    normalized = [
        _normalize_line(line) for line in source_path.read_text(encoding="utf-8").splitlines()
    ]
    populated = [line for line in normalized if line]
    if not populated:
        raise ValueError(f"document is empty: {source_path}")
    lines = tuple(
        SourceLine(line_id=f"{document_id}:L{index:03d}", text=text)
        for index, text in enumerate(populated, start=1)
    )
    return SourceDocument(document_id=document_id, lines=lines)


def load_documents(directory: str | Path) -> dict[str, SourceDocument]:
    root = Path(directory)
    documents = {
        document.document_id: document
        for document in map(load_document, sorted(root.glob("*.txt")))
    }
    if not documents:
        raise ValueError(f"no .txt documents found in {root}")
    return documents


def load_cases(path: str | Path) -> tuple[ExtractionCase, ...]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = TypeAdapter(tuple[ExtractionCase, ...]).validate_python(payload)
    if len({case.document_id for case in cases}) != len(cases):
        raise ValueError("case document IDs must be unique")
    return cases
