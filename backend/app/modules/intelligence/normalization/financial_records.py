"""Normalize existing financial profile records into twin-friendly structures."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$", min_length=3, max_length=3)]


class FinancialEvent(BaseModel):
    """Canonical intelligence event; amounts are unsigned and direction carries the sign."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    source_id: str = Field(min_length=1, max_length=96)
    source_kind: str = Field(min_length=1, max_length=32)
    source_record_id: str | None = Field(default=None, max_length=160)
    event_type: Literal[
        "INCOME",
        "EXPENSE",
        "TRANSFER",
        "PAYMENT",
        "REFUND",
        "REVERSAL",
        "SAVINGS_CONTRIBUTION",
        "COMMITMENT",
        "RECURRING_EXPENSE",
        "OTHER",
    ]
    direction: Literal["INFLOW", "OUTFLOW", "TRANSFER"] | None = None
    amount: Decimal | None = Field(default=None, ge=Decimal("0"))
    currency: CurrencyCode | None = None
    description: str | None = None
    category: str | None = Field(default=None, max_length=64)
    status: str = Field(min_length=1, max_length=32)
    occurred_at: datetime | None = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    verification_status: str = Field(min_length=1, max_length=32)
    confidence: Literal["HIGH", "MODERATE", "LOW", "UNKNOWN"] | None = None
    idempotency_key: str = Field(min_length=1, max_length=64)
    schema_version: str = Field(default="1.0", min_length=1, max_length=32)
    provenance: dict[str, object] = Field(default_factory=dict)

    @field_validator("occurred_at", "recorded_at")
    @classmethod
    def require_timezone_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("Event timestamps must include a timezone")
        return value

    @field_validator("idempotency_key")
    @classmethod
    def require_non_whitespace_key(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("idempotency_key cannot be blank")
        return value

    @model_validator(mode="after")
    def amount_requires_currency(self) -> FinancialEvent:
        if self.amount is not None and self.currency is None:
            raise ValueError("currency is required when amount is known")
        return self


@dataclass(frozen=True)
class NormalizedRecord:
    record_id: UUID
    kind: str
    name: str
    category: str
    amount: Decimal
    currency: str
    frequency: str
    start_date: date
    end_date: date | None
    source: str
    verification_status: str
    confirmed_at: str | None
    is_estimated: bool
    is_outdated: bool
