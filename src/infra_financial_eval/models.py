from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FactStatus = Literal[
    "actual",
    "approved",
    "committed",
    "forecast",
    "assumption",
    "estimate",
    "superseded",
]


class EconomicFact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    metric: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    value: Decimal
    unit: str = Field(min_length=1, max_length=32)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    period: str = Field(min_length=1, max_length=64)
    status: FactStatus
    evidence_line_ids: tuple[str, ...] = Field(min_length=1, max_length=5)
    note: str | None = Field(default=None, max_length=240)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else None

    @field_validator("unit")
    @classmethod
    def normalize_unit(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("evidence_line_ids")
    @classmethod
    def unique_evidence(cls, values: tuple[str, ...]) -> tuple[str, ...]:
        if len(values) != len(set(values)):
            raise ValueError("evidence line IDs must be unique")
        return values


class ValueConflict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    metric: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    values: tuple[Decimal, ...] = Field(min_length=2, max_length=6)
    evidence_line_ids: tuple[str, ...] = Field(min_length=2, max_length=8)
    governing_value: Decimal | None
    resolution: str = Field(min_length=1, max_length=300)


class ExtractionResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    prompt_version: str = Field(pattern=r"^(v[0-9]+|gold)$")
    facts: tuple[EconomicFact, ...]
    conflicts: tuple[ValueConflict, ...]
    summary: str = Field(min_length=1, max_length=1_200)
    limitations: tuple[str, ...] = Field(max_length=8)


class ExtractionCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    document_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    question: str = Field(min_length=10, max_length=600)


class PromptDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str = Field(pattern=r"^v[0-9]+$")
    name: str = Field(min_length=1, max_length=100)
    system_instructions: str = Field(min_length=20)
    task_instructions: str = Field(min_length=20)
