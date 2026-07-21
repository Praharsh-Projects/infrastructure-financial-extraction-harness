from __future__ import annotations

from decimal import Decimal

import pytest

from infra_financial_eval.documents import SourceDocument, SourceLine
from infra_financial_eval.models import EconomicFact, ExtractionResult, ValueConflict


@pytest.fixture
def source_document() -> SourceDocument:
    return SourceDocument(
        document_id="sample-project",
        lines=(
            SourceLine("sample-project:L001", "The board approved EUR 10 million."),
            SourceLine("sample-project:L002", "An earlier EUR 8 million value is superseded."),
        ),
    )


@pytest.fixture
def expected_result() -> ExtractionResult:
    return ExtractionResult(
        document_id="sample-project",
        prompt_version="gold",
        facts=(
            EconomicFact(
                metric="total_capital_budget",
                value=Decimal("10"),
                unit="eur_million",
                currency="EUR",
                period="board approval",
                status="approved",
                evidence_line_ids=("sample-project:L001",),
                note="Current value.",
            ),
            EconomicFact(
                metric="total_capital_budget",
                value=Decimal("8"),
                unit="eur_million",
                currency="EUR",
                period="earlier value",
                status="superseded",
                evidence_line_ids=("sample-project:L002",),
                note="Old value.",
            ),
        ),
        conflicts=(
            ValueConflict(
                metric="total_capital_budget",
                values=(Decimal("8"), Decimal("10")),
                evidence_line_ids=("sample-project:L002", "sample-project:L001"),
                governing_value=Decimal("10"),
                resolution="The approved EUR 10 million value governs.",
            ),
        ),
        summary="The approved budget replaces the earlier value.",
        limitations=(),
    )
