"""Reserved accounts only. No retry of an indeterminate provider write."""

import re

import httpx
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ConflictError, ServiceUnavailableError
from app.modules.payments.models import ReceivingAccount
from app.modules.payments.providers.novac import NovacError
from app.modules.payments.service import adapter_for
from app.modules.users.models import User


def enabled(settings: Settings) -> bool:
    return bool(
        settings.novac_receiving_enabled and settings.novac_public_key and settings.novac_secret_key
    )


async def banks(settings: Settings) -> list[dict[str, str]]:
    if not enabled(settings):
        raise ServiceUnavailableError("Novac receiving is not enabled")
    try:
        rows = await adapter_for(settings).virtual_account_banks("NGN")
    except (NovacError, httpx.HTTPError, ValueError) as exc:
        raise ServiceUnavailableError("Receiving banks unavailable") from exc
    return [
        {"bankCode": r["bankCode"], "bankName": r["bankName"]}
        for r in rows
        if isinstance(r.get("bankCode"), str)
        and 0 < len(r["bankCode"]) <= 32
        and isinstance(r.get("bankName"), str)
        and r["bankName"].strip()
    ]


def view(row: ReceivingAccount) -> dict[str, str | None]:
    return {
        "status": row.status,
        "bankName": row.bank_name,
        "accountName": row.account_name,
        "accountNumber": row.account_number if row.status == "ACTIVE" else None,
        "bankCode": row.bank_code,
        "updatedAt": row.updated_at.isoformat(),
    }


def apply_result(row: ReceivingAccount, data: dict[str, object]) -> None:
    row.status = "REVIEW_REQUIRED"
    if data.get("reference") != f"KOBIQ-{row.user_id}" or data.get("bankCode") != row.bank_code:
        return
    status = str(data.get("status")).upper()
    if status in {"PENDING", "FAILED"}:
        row.status = status
    number, name, bank = data.get("accountNumber"), data.get("accountName"), data.get("bankName")
    if (
        status == "ACTIVE"
        and isinstance(number, str)
        and re.fullmatch("[0-9]{10}", number)
        and isinstance(name, str)
        and 0 < len(name.strip()) <= 160
        and isinstance(bank, str)
        and 0 < len(bank.strip()) <= 160
    ):
        row.account_number = number
        row.account_name = name.strip()
        row.bank_name = bank.strip()
        row.status = "ACTIVE"


async def reserve(
    session: AsyncSession, settings: Settings, user: User, code: str
) -> dict[str, str | None]:
    if not enabled(settings):
        raise ServiceUnavailableError("Novac receiving is not enabled")
    existing = await session.get(ReceivingAccount, user.id)
    if existing:
        if existing.bank_code != code:
            raise ConflictError("A receiving request already exists")
        return view(existing)
    if not any(r["bankCode"] == code for r in await banks(settings)):
        raise AppError("Select a supported receiving bank")
    row = await session.scalar(
        insert(ReceivingAccount)
        .values(user_id=user.id, bank_code=code, status="REQUESTED")
        .on_conflict_do_nothing()
        .returning(ReceivingAccount)
    )
    if row is None:
        raise ConflictError("Request already submitted. Refresh to check status.")
    await session.commit()
    try:
        data = await adapter_for(settings).create_virtual_account(
            reference=f"KOBIQ-{user.id}",
            account_name=f"{user.first_name} {user.last_name}",
            bank_code=code,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            account_type="reserved",
        )
        apply_result(row, data)
    except (NovacError, httpx.HTTPError, ValueError):
        row.status = "REVIEW_REQUIRED"
    await session.commit()
    await session.refresh(row)
    return view(row)
