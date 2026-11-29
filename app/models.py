from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Confidence = Literal["high", "medium", "low", "unknown"]


class FieldConfidence(BaseModel):
    value: str | None = None
    confidence: Confidence = "unknown"
    source: str | None = None


class InvoiceFields(BaseModel):
    model_config = ConfigDict(extra="ignore")

    invoice_number: str | None = None
    invoice_date: date | None = None
    seller: str | None = None
    customer: str | None = None
    subtotal: Decimal | None = Field(default=None, ge=0)
    tax: Decimal | None = Field(default=None, ge=0)
    total: Decimal | None = Field(default=None, ge=0)
    currency: str | None = None

    @field_validator("invoice_number", "seller", "customer", "currency", mode="before")
    @classmethod
    def empty_strings_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class InvoiceResult(BaseModel):
    id: str
    filename: str
    status: Literal["success", "partial", "error"]
    fields: InvoiceFields = Field(default_factory=InvoiceFields)
    confidences: dict[str, FieldConfidence] = Field(default_factory=dict)
    extracted_text: str = ""
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None
    ocr_engine: str | None = None
    pages: int = 1


class ExtractionResponse(BaseModel):
    results: list[InvoiceResult]


def decimal_to_float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None
