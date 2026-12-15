"""The signed-in user's own data only. Staff have no route to anyone's finances."""

from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.financial_profiles import service
from app.modules.financial_profiles.domain import Kind
from app.modules.financial_profiles.models import BalanceSnapshot
from app.modules.financial_profiles.schemas import (
    BalanceCreate,
    BalanceView,
    Preferences,
    RecordCreate,
    RecordUpdate,
    RecordView,
)
from app.shared.money import quantize
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/finance", tags=["financial profile"])


@router.post("/records", status_code=201)
async def create_record(
    data: RecordCreate, principal: PrincipalDep, session: SessionDep
) -> RecordView:
    return service.view(await service.create_record(session, principal.user, data))


@router.get("/records")
async def list_records(
    principal: PrincipalDep,
    session: SessionDep,
    kind: Kind | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[RecordView]:
    rows, total = await service.list_records(
        session, principal.user.id, kind=kind, limit=limit, offset=offset
    )
    return Page(items=[service.view(r) for r in rows], total=total, limit=limit, offset=offset)


@router.get("/records/{record_id}")
async def read_record(record_id: UUID, principal: PrincipalDep, session: SessionDep) -> RecordView:
    return service.view(await service.get_record(session, principal.user.id, record_id))


@router.patch("/records/{record_id}")
async def update_record(
    record_id: UUID, data: RecordUpdate, principal: PrincipalDep, session: SessionDep
) -> RecordView:
    return service.view(await service.update_record(session, principal.user.id, record_id, data))


@router.post("/records/{record_id}/confirm")
async def confirm_record(
    record_id: UUID, principal: PrincipalDep, session: SessionDep
) -> RecordView:
    """Say a record is still accurate, without changing it."""
    return service.view(await service.confirm_record(session, principal.user.id, record_id))


@router.delete("/records/{record_id}", status_code=204)
async def delete_record(record_id: UUID, principal: PrincipalDep, session: SessionDep) -> None:
    await service.delete_record(session, principal.user.id, record_id)


def _balance(snapshot: BalanceSnapshot) -> BalanceView:
    return BalanceView(
        amount=str(quantize(snapshot.amount)),
        as_of=snapshot.as_of,
        source=snapshot.source,
        verification_status=snapshot.verification_status,
    )


@router.post("/balance", status_code=201)
async def add_balance(
    data: BalanceCreate, principal: PrincipalDep, session: SessionDep
) -> BalanceView:
    return _balance(await service.add_balance(session, principal.user.id, data))


@router.get("/balance")
async def read_balance(principal: PrincipalDep, session: SessionDep) -> BalanceView | None:
    """`null` means no balance has been recorded. That is not the same as zero."""
    snapshot = await service.latest_balance(session, principal.user.id)
    return _balance(snapshot) if snapshot else None


@router.get("/preferences")
async def read_preferences(principal: PrincipalDep, session: SessionDep) -> Preferences:
    return await service.get_preferences(session, principal.user.id)


@router.put("/preferences")
async def set_preferences(
    data: Preferences, principal: PrincipalDep, session: SessionDep
) -> Preferences:
    return await service.set_preferences(session, principal.user.id, data)
