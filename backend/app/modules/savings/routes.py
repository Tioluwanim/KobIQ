"""Savings planning and tracking. Nothing here moves or holds money."""

from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.savings import service
from app.modules.savings.domain import PlanStatus
from app.modules.savings.schemas import (
    ContributionCreate,
    ContributionView,
    Overview,
    PlanCreate,
    PlanUpdate,
    PlanView,
)
from app.shared.idempotency import IdempotencyKey
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/savings", tags=["savings"])


@router.post("/plans", status_code=201)
async def create_plan(data: PlanCreate, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.create_plan(session, principal.user, data)


@router.get("/plans")
async def list_plans(
    principal: PrincipalDep,
    session: SessionDep,
    status: PlanStatus | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[PlanView]:
    items, total = await service.list_plans(
        session, principal.user.id, status=status, limit=limit, offset=offset
    )
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/plans/{plan_id}")
async def read_plan(plan_id: UUID, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.show(session, await service.get_plan(session, principal.user.id, plan_id))


@router.patch("/plans/{plan_id}")
async def update_plan(
    plan_id: UUID, data: PlanUpdate, principal: PrincipalDep, session: SessionDep
) -> PlanView:
    return await service.update_plan(session, principal.user.id, plan_id, data)


@router.post("/plans/{plan_id}/pause")
async def pause(plan_id: UUID, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.change_status(session, principal.user.id, plan_id, PlanStatus.PAUSED)


@router.post("/plans/{plan_id}/resume")
async def resume(plan_id: UUID, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.change_status(session, principal.user.id, plan_id, PlanStatus.ACTIVE)


@router.post("/plans/{plan_id}/complete")
async def complete(plan_id: UUID, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.change_status(session, principal.user.id, plan_id, PlanStatus.COMPLETED)


@router.post("/plans/{plan_id}/cancel")
async def cancel(plan_id: UUID, principal: PrincipalDep, session: SessionDep) -> PlanView:
    return await service.change_status(session, principal.user.id, plan_id, PlanStatus.CANCELLED)


@router.post("/plans/{plan_id}/contributions", status_code=201)
async def report_contribution(
    plan_id: UUID,
    data: ContributionCreate,
    key: IdempotencyKey,
    principal: PrincipalDep,
    session: SessionDep,
) -> ContributionView:
    row = await service.report_contribution(session, principal.user.id, plan_id, data, key)
    return service.contribution_view(row)


@router.get("/plans/{plan_id}/contributions")
async def plan_history(
    plan_id: UUID,
    principal: PrincipalDep,
    session: SessionDep,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ContributionView]:
    rows, total = await service.history(
        session, principal.user.id, plan_id=plan_id, limit=limit, offset=offset
    )
    items = [service.contribution_view(r) for r in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("/plans/{plan_id}/contributions/{contribution_id}/void")
async def void_contribution(
    plan_id: UUID, contribution_id: UUID, principal: PrincipalDep, session: SessionDep
) -> ContributionView:
    row = await service.void_contribution(session, principal.user.id, plan_id, contribution_id)
    return service.contribution_view(row)


@router.get("/contributions")
async def all_history(
    principal: PrincipalDep, session: SessionDep, limit: Limit = 50, offset: Offset = 0
) -> Page[ContributionView]:
    rows, total = await service.history(
        session, principal.user.id, plan_id=None, limit=limit, offset=offset
    )
    items = [service.contribution_view(r) for r in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/overview")
async def overview(principal: PrincipalDep, session: SessionDep) -> Overview:
    return await service.overview(session, principal.user.id)
