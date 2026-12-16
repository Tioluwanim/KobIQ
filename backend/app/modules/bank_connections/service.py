from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ConflictError, NotFoundError, ServiceUnavailableError
from app.modules.bank_connections.models import (
    BankAccount,
    BankConnection,
    BankConsent,
    BankTransaction,
)
from app.modules.bank_connections.providers.mono.client import MonoClient, ReconnectRequired
from app.modules.bank_connections.providers.mono.mapper import (
    normalize_account,
    normalize_transaction,
)
from app.modules.payments.jobs import refresh_job


def _now() -> datetime:
    return datetime.now(UTC)


def _mono_client(settings: Settings) -> MonoClient:
    if not settings.mono_enabled:
        raise ServiceUnavailableError(
            "Bank connection is temporarily unavailable. You can continue managing your "
            "finances manually."
        )
    if not settings.mono_secret_key:
        raise ServiceUnavailableError("Bank connection is not configured")
    return MonoClient(
        secret_key=settings.mono_secret_key.get_secret_value(),
        base_url=settings.mono_base_url,
        timeout=settings.mono_timeout_seconds,
    )


async def start_connection(
    session: AsyncSession,
    settings: Settings,
    *,
    user_id: UUID,
    consent_accepted: bool,
    consent_version: str,
) -> BankConnection:
    if not settings.mono_enabled:
        raise ServiceUnavailableError(
            "Bank connection is temporarily unavailable. You can continue managing your "
            "finances manually."
        )
    if not consent_accepted:
        raise AppError("Consent is required before connecting a bank account")

    conn = BankConnection(
        user_id=user_id,
        provider="mono",
        status="PENDING",
        consent_status="GRANTED",
        data_status="UNKNOWN",
    )
    session.add(conn)
    await session.flush()
    session.add(
        BankConsent(
            user_id=user_id,
            connection_id=conn.id,
            provider="mono",
            consent_version=consent_version,
            scopes=["accounts", "transactions", "identity"],
            purpose=(
                "Allow KobIQ to read permissioned bank account and transaction data for your "
                "financial dashboard."
            ),
            granted_at=_now(),
            status="GRANTED",
        )
    )
    await session.commit()
    await session.refresh(conn)
    return conn


async def _sync_transactions_for_account(
    session: AsyncSession, client: MonoClient, *, conn: BankConnection, account: BankAccount
) -> int:
    if not conn.provider_account_id:
        return 0
    seen: set[str] = set()
    imported = 0
    page = 1
    limit = 50
    while True:
        payload = await client.get_transactions(
            conn.provider_account_id,
            page=page,
            limit=limit,
        )
        items = None
        if isinstance(payload.get("data"), list):
            items = payload["data"]
        elif isinstance(payload.get("data"), dict):
            nested = payload["data"].get("data")
            if isinstance(nested, list):
                items = nested
        if items is None:
            raise ServiceUnavailableError("Mono returned incomplete transaction data")
        if not items:
            break
        batch = {}
        for item in items:
            if not isinstance(item, dict):
                raise ServiceUnavailableError("Mono transaction is incomplete")
            norm = normalize_transaction(item, account_currency=account.currency)
            if norm is None:
                raise ServiceUnavailableError("Mono transaction could not be validated")
            if norm.provider_transaction_id not in seen:
                seen.add(norm.provider_transaction_id)
                batch[norm.provider_transaction_id] = norm
        # The connection is locked for the entire sync. Reload old mappings
        # from provider evidence rather than rescaling historic amounts blindly.
        existing = {
            tx.provider_transaction_id: tx
            for tx in await session.scalars(
                select(BankTransaction).where(
                    BankTransaction.bank_account_id == account.id,
                    BankTransaction.provider_transaction_id.in_(batch.keys()),
                )
            )
        }
        for key, item_data in batch.items():
            tx = existing.get(key)
            if tx is None:
                tx = BankTransaction(
                    bank_account_id=account.id, provider_transaction_id=key, source="MONO"
                )
                session.add(tx)
                imported += 1
            tx.amount = item_data.amount
            tx.currency = item_data.currency
            tx.direction = item_data.direction
            tx.narration = item_data.narration
            tx.transaction_at = item_data.transaction_at
            tx.posted_at = item_data.posted_at
            tx.category = item_data.category
            tx.balance_after = item_data.balance_after
            tx.raw_metadata = item_data.raw_metadata
        if len(items) < limit:
            break
        page += 1
        if page > 100:
            raise ServiceUnavailableError("Bank history exceeded the sync limit")
    return imported


async def complete_connection(
    session: AsyncSession, settings: Settings, *, user_id: UUID, connection_id: UUID, code: str
) -> BankConnection:
    conn = await session.scalar(
        select(BankConnection)
        .where(BankConnection.id == connection_id, BankConnection.user_id == user_id)
        .with_for_update()
    )
    if conn is None:
        raise NotFoundError("Bank connection not found")
    if conn.status != "PENDING" or conn.consent_status != "GRANTED":
        raise ConflictError("This bank connection is no longer active")

    client = _mono_client(settings)
    exchanged = await client.exchange_code(code)
    account_id = None
    if isinstance(exchanged.get("id"), str):
        account_id = exchanged["id"]
    elif isinstance(exchanged.get("data"), dict) and isinstance(exchanged["data"].get("id"), str):
        account_id = exchanged["data"]["id"]
    elif isinstance(exchanged.get("account"), dict) and isinstance(
        exchanged["account"].get("id"), str
    ):
        account_id = exchanged["account"]["id"]
    if not account_id:
        raise ServiceUnavailableError("Mono did not return a bank account identifier")

    previous = await session.scalar(
        select(BankConnection)
        .where(BankConnection.provider_account_id == account_id, BankConnection.provider == "mono")
        .with_for_update()
    )
    if previous is not None:
        if previous.user_id != user_id or previous.status not in {"DISCONNECTED", "EXPIRED"}:
            raise ConflictError("This bank is already linked. Review your connections.")
        previous.provider_account_id = None
        await session.flush()
    conn.provider_account_id = account_id
    conn.status = "CONNECTED"
    conn.failure_reason = None
    conn.last_sync_attempt_at = _now()

    account_payload = await client.get_account(account_id)
    try:
        normalized = normalize_account(account_payload, provider_account_id=account_id)
    except ValueError as exc:
        raise ServiceUnavailableError("Unable to validate NGN bank account details") from exc
    conn.institution_name = normalized.institution_name
    conn.data_status = normalized.data_status

    acct = await session.scalar(
        select(BankAccount)
        .where(
            BankAccount.connection_id == conn.id,
            BankAccount.provider_account_id == account_id,
        )
        .with_for_update()
    )
    if acct is None:
        acct = BankAccount(connection_id=conn.id, provider_account_id=account_id)
        session.add(acct)
    acct.institution_name = normalized.institution_name
    acct.account_name = normalized.account_name
    acct.account_number_masked = normalized.account_number_masked
    acct.account_type = normalized.account_type
    acct.currency = normalized.currency
    acct.balance_available = normalized.balance_available
    acct.balance_ledger = normalized.balance_ledger
    acct.data_status = normalized.data_status

    await session.flush()
    imported = await _sync_transactions_for_account(session, client, conn=conn, account=acct)
    conn.last_sync_at = _now()
    session.add(refresh_job(conn.user_id))
    await session.commit()
    await session.refresh(conn)
    conn.imported_count = imported  # type: ignore[attr-defined]
    return conn


async def list_connections(session: AsyncSession, *, user_id: UUID) -> list[BankConnection]:
    rows = await session.scalars(
        select(BankConnection)
        .where(BankConnection.user_id == user_id)
        .order_by(BankConnection.created_at.desc())
    )
    return list(rows)


async def get_connection_owned(
    session: AsyncSession, *, user_id: UUID, connection_id: UUID
) -> BankConnection:
    conn = await session.scalar(
        select(BankConnection).where(
            BankConnection.id == connection_id, BankConnection.user_id == user_id
        )
    )
    if conn is None:
        raise NotFoundError("Bank connection not found")
    return conn


async def list_accounts(session: AsyncSession, *, connection_id: UUID) -> list[BankAccount]:
    rows = await session.scalars(
        select(BankAccount)
        .where(BankAccount.connection_id == connection_id)
        .order_by(BankAccount.created_at.desc())
    )
    return list(rows)


async def list_transactions(
    session: AsyncSession, *, user_id: UUID, connection_id: UUID, limit: int = 50
) -> list[BankTransaction]:
    conn = await get_connection_owned(session, user_id=user_id, connection_id=connection_id)
    if conn.status != "CONNECTED" or conn.consent_status != "GRANTED":
        raise ConflictError("Reconnect your bank to see imports")
    acct_rows = await session.scalars(
        select(BankAccount.id).where(BankAccount.connection_id == conn.id)
    )
    acct_ids = list(acct_rows)
    if not acct_ids:
        return []
    rows = await session.scalars(
        select(BankTransaction)
        .where(BankTransaction.bank_account_id.in_(acct_ids))
        .order_by(BankTransaction.transaction_at.desc())
        .limit(limit)
    )
    return list(rows)


async def disconnect_connection(
    session: AsyncSession, settings: Settings, *, user_id: UUID, connection_id: UUID
) -> BankConnection:
    conn = await session.scalar(
        select(BankConnection)
        .where(BankConnection.id == connection_id, BankConnection.user_id == user_id)
        .with_for_update()
    )
    if conn is None:
        raise NotFoundError("Bank connection not found")
    if conn.status == "DISCONNECTED":
        return conn
    if conn.provider_account_id and settings.mono_enabled and settings.mono_secret_key:
        client = _mono_client(settings)
        try:
            await client.unlink(conn.provider_account_id)
        except ServiceUnavailableError:
            conn.failure_reason = "Provider unlink failed; local access revoked"
    conn.status = "DISCONNECTED"
    conn.consent_status = "REVOKED"
    conn.disconnected_at = _now()
    consent = await session.scalar(
        select(BankConsent)
        .where(BankConsent.connection_id == conn.id, BankConsent.status == "GRANTED")
        .order_by(BankConsent.created_at.desc())
    )
    if consent:
        consent.status = "REVOKED"
        consent.revoked_at = _now()
    session.add(refresh_job(conn.user_id))
    await session.commit()
    await session.refresh(conn)
    return conn


async def sync_connection(
    session: AsyncSession, settings: Settings, *, user_id: UUID, connection_id: UUID
) -> tuple[BankConnection, int]:
    conn = await session.scalar(
        select(BankConnection)
        .where(BankConnection.id == connection_id, BankConnection.user_id == user_id)
        .with_for_update()
    )
    if conn is None:
        raise NotFoundError("Bank connection not found")
    if conn.status != "CONNECTED":
        raise ConflictError("Only connected bank accounts can be synced")
    if conn.consent_status != "GRANTED":
        raise ConflictError("Bank consent has been revoked")
    client = _mono_client(settings)
    account = await session.scalar(
        select(BankAccount)
        .where(BankAccount.connection_id == conn.id)
        .order_by(BankAccount.created_at.desc())
    )
    if account is None:
        raise NotFoundError("Connected bank account record not found")
    try:
        payload = await client.get_account(account.provider_account_id)
    except ReconnectRequired:
        conn.status = "EXPIRED"
        conn.failure_reason = "Bank access needs renewal. Reconnect with fresh consent."
        conn.last_sync_attempt_at = _now()
        session.add(refresh_job(user_id))
        await session.commit()
        raise
    if not payload:
        raise ServiceUnavailableError("Bank details missing. Check your connection.")
    try:
        details = normalize_account(payload, provider_account_id=account.provider_account_id)
    except ValueError as exc:
        raise ServiceUnavailableError("Unable to validate NGN bank account details") from exc
    account.balance_available = details.balance_available
    account.balance_ledger = details.balance_ledger
    conn.data_status = account.data_status = details.data_status
    conn.failure_reason = None
    imported = await _sync_transactions_for_account(session, client, conn=conn, account=account)
    conn.last_sync_attempt_at = _now()
    conn.last_sync_at = _now()
    session.add(refresh_job(conn.user_id))
    await session.commit()
    await session.refresh(conn)
    return conn, imported
