from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import Principal, require
from app.modules.opportunities import service
from app.modules.opportunities.domain import ReportStatus, Status
from app.modules.opportunities.schemas import (
    Approve,
    Reject,
    Remove,
    ReportView,
    Resolve,
    StaffOpportunity,
)
from app.modules.users.permissions import Permission
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/admin", tags=["moderation"])

Moderator = Annotated[Principal, Depends(require(Permission.MODERATE_OPPORTUNITIES))]


@router.get("/opportunities")
async def queue(
    _: Moderator,
    session: SessionDep,
    status: Status = Status.PENDING_REVIEW,
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[StaffOpportunity]:
    rows, total = await service.queue(session, status, limit=limit, offset=offset)
    items = await service.staff_views(session, rows)
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/opportunities/{opportunity_id}")
async def read(opportunity_id: UUID, _: Moderator, session: SessionDep) -> StaffOpportunity:
    row = await service.get_any(session, opportunity_id)
    return (await service.staff_views(session, [row]))[0]


@router.post("/opportunities/{opportunity_id}/approve")
async def approve(
    opportunity_id: UUID, data: Approve, principal: Moderator, session: SessionDep
) -> StaffOpportunity:
    row = await service.approve(session, principal.user.id, opportunity_id, data)
    return (await service.staff_views(session, [row]))[0]


@router.post("/opportunities/{opportunity_id}/reject")
async def reject(
    opportunity_id: UUID, data: Reject, principal: Moderator, session: SessionDep
) -> StaffOpportunity:
    row = await service.reject(
        session, principal.user.id, opportunity_id, data.version, data.reason
    )
    return (await service.staff_views(session, [row]))[0]


@router.post("/opportunities/{opportunity_id}/remove")
async def remove(
    opportunity_id: UUID, data: Remove, principal: Moderator, session: SessionDep
) -> StaffOpportunity:
    row = await service.remove(session, principal.user.id, opportunity_id, data.reason)
    return (await service.staff_views(session, [row]))[0]


@router.get("/opportunity-reports")
async def reports(
    _: Moderator,
    session: SessionDep,
    status: ReportStatus = ReportStatus.OPEN,
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[ReportView]:
    rows, total = await service.list_reports(session, status, limit=limit, offset=offset)
    items = [ReportView.model_validate(r) for r in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.post("/opportunity-reports/{report_id}/resolve")
async def resolve(
    report_id: UUID, data: Resolve, principal: Moderator, session: SessionDep
) -> ReportView:
    row = await service.resolve_report(
        session, principal.user.id, report_id, data.action, data.reason
    )
    return ReportView.model_validate(row)
