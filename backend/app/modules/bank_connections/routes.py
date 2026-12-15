from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import SessionDep, SettingsDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.bank_connections import service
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
