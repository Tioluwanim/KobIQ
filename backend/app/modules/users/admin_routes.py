from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import SessionDep
from app.modules.audit import service as audit
from app.modules.auth.dependencies import Principal, require
from app.modules.users import service
from app.modules.users.permissions import Permission, has_permission
from app.modules.users.schemas import AuditEntry, Reason, RoleChange, StaffUserView
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/admin", tags=["admin"])

Viewer = Annotated[Principal, Depends(require(Permission.VIEW_USERS))]
Manager = Annotated[Principal, Depends(require(Permission.MANAGE_USERS))]
Auditor = Annotated[Principal, Depends(require(Permission.VIEW_AUDIT_LOG))]


def _full(principal: Principal) -> bool:
    return has_permission(principal.user.role, Permission.VIEW_USER_CONTACTS)


@router.get("/users")
async def list_users(
    principal: Viewer, session: SessionDep, limit: Limit = 20, offset: Offset = 0
) -> Page[StaffUserView]:
    full = _full(principal)
    users, total = await service.list_users(session, principal.user, limit=limit, offset=offset)
    items = [StaffUserView.of(u, full_contacts=full) for u in users]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/users/{user_id}")
async def read_user(user_id: UUID, principal: Viewer, session: SessionDep) -> StaffUserView:
    full = _full(principal)
    user = await service.view_user(session, principal.user, user_id)
    return StaffUserView.of(user, full_contacts=full)


@router.put("/users/{user_id}/role")
async def change_role(
    user_id: UUID, data: RoleChange, principal: Manager, session: SessionDep
) -> StaffUserView:
    user = await service.change_role(session, principal, user_id, data.role)
    return StaffUserView.of(user, full_contacts=True)


@router.post("/users/{user_id}/suspend")
async def suspend(
    user_id: UUID, data: Reason, principal: Manager, session: SessionDep
) -> StaffUserView:
    user = await service.set_suspended(
        session, principal, user_id, suspended=True, reason=data.reason
    )
    return StaffUserView.of(user, full_contacts=True)


@router.post("/users/{user_id}/reactivate")
async def reactivate(
    user_id: UUID, data: Reason, principal: Manager, session: SessionDep
) -> StaffUserView:
    user = await service.set_suspended(
        session, principal, user_id, suspended=False, reason=data.reason
    )
    return StaffUserView.of(user, full_contacts=True)


@router.get("/audit-logs")
async def audit_logs(
    _: Auditor, session: SessionDep, limit: Limit = 20, offset: Offset = 0
) -> Page[AuditEntry]:
    entries, total = await audit.list_entries(session, limit=limit, offset=offset)
    items = [AuditEntry.model_validate(e) for e in entries]
    return Page(items=items, total=total, limit=limit, offset=offset)
