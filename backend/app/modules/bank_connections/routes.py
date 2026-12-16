from uuid import UUID

from fastapi import APIRouter, Header, Request, Response
from sqlalchemy import select

from app.api.dependencies import SessionDep, SettingsDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.bank_connections import service
from app.modules.bank_connections.models import BankConnection
from app.modules.bank_connections.providers.mono.client import verify_mono_webhook_signature
from app.modules.bank_connections.schemas import (
    BankConnectCompleteRequest,
    BankConnectionView,
    BankConnectStartRequest,
    BankConnectStartResponse,
    BankSyncResponse,
    BankTransactionView,
)

router = APIRouter(prefix="/bank-connections", tags=["bank connections"])


def _view(conn, accounts=None) -> BankConnectionView:
    return BankConnectionView(
        id=str(conn.id),
        provider=conn.provider,
        status=conn.status,
        data_status=conn.data_status,
        consent_status=conn.consent_status,
        institution_name=conn.institution_name,
        provider_account_id=conn.provider_account_id,
        last_sync_at=conn.last_sync_at.isoformat() if conn.last_sync_at else None,
        accounts=[
            {
                "id": str(a.id),
                "institution_name": a.institution_name,
                "account_name": a.account_name,
                "account_number_masked": a.account_number_masked,
                "account_type": a.account_type,
                "currency": a.currency,
                "balance_available": (
                    str(a.balance_available) if a.balance_available is not None else None
                ),
                "data_status": a.data_status,
            }
            for a in (accounts or [])
        ],
    )


@router.post("/start", response_model=BankConnectStartResponse)
async def start(
    data: BankConnectStartRequest,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
):
    conn = await service.start_connection(
        session,
        settings,
        user_id=principal.user.id,
        consent_accepted=data.consent_accepted,
        consent_version=data.consent_version,
    )
    return BankConnectStartResponse(
        connection_id=str(conn.id),
        provider="mono",
        widget_enabled=bool(settings.mono_enabled and settings.mono_public_key),
        public_key=(
            settings.mono_public_key.get_secret_value() if settings.mono_public_key else None
        ),
        message="Consent recorded. Continue with Mono Connect to authenticate with your bank.",
    )


@router.post("/complete", response_model=BankConnectionView)
async def complete(
    data: BankConnectCompleteRequest,
    principal: PrincipalDep,
    session: SessionDep,
    settings: SettingsDep,
):
    conn = await service.complete_connection(
        session,
        settings,
        user_id=principal.user.id,
        connection_id=UUID(data.connection_id),
        code=data.code,
    )
    accounts = await service.list_accounts(session, connection_id=conn.id)
    return _view(conn, accounts)


@router.get("", response_model=list[BankConnectionView])
async def list_connections(principal: PrincipalDep, session: SessionDep):
    conns = await service.list_connections(session, user_id=principal.user.id)
    result = []
    for conn in conns:
        accounts = await service.list_accounts(session, connection_id=conn.id)
        result.append(_view(conn, accounts))
    return result


@router.get("/{connection_id}/transactions", response_model=list[BankTransactionView])
async def transactions(connection_id: str, principal: PrincipalDep, session: SessionDep):
    rows = await service.list_transactions(
        session,
        user_id=principal.user.id,
        connection_id=UUID(connection_id),
    )
    return [
        BankTransactionView(
            id=str(tx.id),
            provider_transaction_id=tx.provider_transaction_id,
            amount=str(tx.amount),
            currency=tx.currency,
            direction=tx.direction,
            narration=tx.narration,
            transaction_at=tx.transaction_at.isoformat(),
            category=tx.category,
            source=tx.source,
        )
        for tx in rows
    ]


@router.post("/{connection_id}/sync", response_model=BankSyncResponse)
async def sync(
    connection_id: str, principal: PrincipalDep, session: SessionDep, settings: SettingsDep
):
    conn, imported = await service.sync_connection(
        session,
        settings,
        user_id=principal.user.id,
        connection_id=UUID(connection_id),
    )
    return BankSyncResponse(
        connection_id=str(conn.id),
        status=conn.status,
        imported=imported,
        message="Sync completed.",
    )


@router.post("/{connection_id}/disconnect", response_model=BankConnectionView)
async def disconnect(
    connection_id: str, principal: PrincipalDep, session: SessionDep, settings: SettingsDep
):
    conn = await service.disconnect_connection(
        session,
        settings,
        user_id=principal.user.id,
        connection_id=UUID(connection_id),
    )
    accounts = await service.list_accounts(session, connection_id=conn.id)
    return _view(conn, accounts)


@router.post("/webhooks/mono", include_in_schema=False)
async def mono_webhook(
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    mono_webhook_secret: str | None = Header(default=None, alias="mono-webhook-secret"),
):
    raw_body = await request.body()
    if not verify_mono_webhook_signature(
        raw_body,
        mono_webhook_secret,
        settings.mono_webhook_secret.get_secret_value()
        if settings.mono_webhook_secret
        else None,
    ):
        return Response(status_code=401)
    payload = await request.json()
    event = payload.get("event") if isinstance(payload, dict) else None
    event_id = payload.get("event_id") if isinstance(payload, dict) else None
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return Response(status_code=200)
    account = data.get("account") if isinstance(data.get("account"), dict) else data
    provider_account_id = account.get("_id") or account.get("id")
    if isinstance(provider_account_id, str):
        conn = await session.scalar(
            select(BankConnection).where(
                BankConnection.provider_account_id == provider_account_id
            )
        )
        if conn is not None:
            if event == "mono.events.account_updated":
                meta = data.get("meta")
                if isinstance(meta, dict) and meta.get("data_status"):
                    conn.data_status = str(meta["data_status"])
            elif event == "mono.events.account_connected":
                conn.status = "CONNECTED"
                conn.consent_status = "GRANTED"
            await session.commit()
    return Response(
        status_code=200,
        headers={"X-KobIQ-Webhook-Event": str(event_id or event or "received")},
    )
