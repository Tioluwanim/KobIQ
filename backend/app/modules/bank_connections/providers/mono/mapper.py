from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from app.modules.bank_connections.contracts import NormalizedBankAccount, NormalizedBankTransaction


def _as_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _as_decimal(v: Any) -> Decimal | None:
    if v is None or v == "":
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


def _parse_dt(v: Any) -> datetime | None:
    if not isinstance(v, str) or not v.strip():
        return None
    s = v.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def normalize_account(
    payload: dict[str, Any], *, provider_account_id: str
) -> NormalizedBankAccount:
    # Defensive mapping for Mono variants; raw payload stays in provider layer.
    root = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    account = root.get("account") if isinstance(root.get("account"), dict) else root
    institution = root.get("institution") if isinstance(root.get("institution"), dict) else {}
    meta = root.get("meta") if isinstance(root.get("meta"), dict) else {}

    currency = (_as_str(account.get("currency")) or "NGN").upper()
    available = _as_decimal(account.get("balance"))
    if available is None:
        available = _as_decimal(account.get("available_balance"))
    # Balance units can vary by provider response; keep value as returned and expose data_status.
    data_status = (_as_str(meta.get("data_status")) or "UNKNOWN").upper()

    acct_num = _as_str(account.get("account_number")) or _as_str(account.get("accountNumber"))
    masked = None
    if acct_num:
        masked = f"****{acct_num[-4:]}" if len(acct_num) >= 4 else acct_num

    return NormalizedBankAccount(
        provider_account_id=provider_account_id,
        institution_name=_as_str(institution.get("name")) or _as_str(account.get("institution")),
        account_name=_as_str(account.get("name")),
        account_number_masked=masked,
        account_type=_as_str(account.get("type")),
        currency=currency,
        balance_available=available,
        balance_ledger=_as_decimal(account.get("ledger_balance")),
        data_status=data_status,
    )


def normalize_transaction(
    item: dict[str, Any], *, account_currency: str = "NGN"
) -> NormalizedBankTransaction | None:
    provider_id = (
        _as_str(item.get("_id")) or _as_str(item.get("id")) or _as_str(item.get("transaction_id"))
    )
    if not provider_id:
        return None

    raw_amount = _as_decimal(item.get("amount"))
    if raw_amount is None:
        return None

    tx_type = (_as_str(item.get("type")) or "").lower()
    if tx_type in {"credit", "cr"}:
        direction = "CREDIT"
    elif tx_type in {"debit", "dr"}:
        direction = "DEBIT"
    else:
        direction = "DEBIT"
    amount = abs(raw_amount)

    # Mono transactions are commonly in kobo for NGN. Convert when integer-like minor units.
    currency = (_as_str(item.get("currency")) or account_currency or "NGN").upper()
    if currency == "NGN" and amount == amount.to_integral_value() and amount >= 100:
        amount = amount / Decimal("100")

    dt = _parse_dt(item.get("date")) or _parse_dt(item.get("created_at")) or datetime.now(UTC)
    posted = _parse_dt(item.get("value_date")) or _parse_dt(item.get("posted_at"))

    bal = _as_decimal(item.get("balance"))
    if currency == "NGN" and bal is not None and bal == bal.to_integral_value() and bal >= 100:
        bal = bal / Decimal("100")

    narration = _as_str(item.get("narration")) or _as_str(item.get("description"))
    category = _as_str(item.get("category"))
    return NormalizedBankTransaction(
        provider_transaction_id=provider_id,
        amount=amount,
        currency=currency,
        direction=direction,
        narration=narration,
        transaction_at=dt,
        posted_at=posted,
        category=category,
        balance_after=bal,
        raw_metadata={"provider": "mono", "raw_type": tx_type or None, "raw_id": provider_id},
    )
