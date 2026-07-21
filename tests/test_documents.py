from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from infra_financial_eval.documents import load_cases, load_document, load_documents


def test_load_document_normalizes_lines_and_assigns_stable_ids(tmp_path: Path) -> None:
    path = tmp_path / "My Project.txt"
    path.write_text("  First   statement.  \n\nSecond statement.\n", encoding="utf-8")

    document = load_document(path)

    assert document.document_id == "my-project"
    assert document.render_numbered() == (
        "[my-project:L001] First statement.\n[my-project:L002] Second statement."
    )
    assert document.line_ids == frozenset({"my-project:L001", "my-project:L002"})


def test_load_document_rejects_missing_or_empty_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="does not exist"):
        load_document(tmp_path / "missing.txt")
    empty = tmp_path / "empty.txt"
    empty.write_text(" \n\t\n", encoding="utf-8")
    with pytest.raises(ValueError, match="document is empty"):
        load_document(empty)


def test_load_documents_requires_text_files(tmp_path: Path) -> None:
    (tmp_path / "ignored.md").write_text("content", encoding="utf-8")
    with pytest.raises(ValueError, match="no .txt documents"):
        load_documents(tmp_path)


def test_load_cases_validates_uniqueness_and_schema(tmp_path: Path) -> None:
    cases_path = tmp_path / "cases.json"
    valid = [{"document_id": "alpha", "question": "Extract all stated financial facts."}]
    cases_path.write_text(json.dumps(valid), encoding="utf-8")
    assert load_cases(cases_path)[0].document_id == "alpha"

    cases_path.write_text(json.dumps(valid * 2), encoding="utf-8")
    with pytest.raises(ValueError, match="must be unique"):
        load_cases(cases_path)

    cases_path.write_text(
        json.dumps([{"document_id": "INVALID", "question": "short"}]), encoding="utf-8"
    )
    with pytest.raises(ValidationError):
        load_cases(cases_path)
