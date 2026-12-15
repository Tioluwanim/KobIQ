from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class NormalizedBankAccount:
    provider_account_id: str
    institution_name: str | None
    account_name: str | None
    account_number_masked: str | None
    account_type: str | None
    currency: str
    balance_available: Decimal | None
    balance_ledger: Decimal | None
    data_status: str


@dataclass(frozen=True)
class NormalizedBankTransaction:
    provider_transaction_id: str
    amount: Decimal
    currency: str
    direction: str  # DEBIT/CREDIT
    narration: str | None
    transaction_at: datetime
    posted_at: datetime | None
    category: str | None
    balance_after: Decimal | None
    raw_metadata: dict[str, object]
