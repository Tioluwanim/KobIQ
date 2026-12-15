"""Normalize existing financial profile records into twin-friendly structures."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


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
