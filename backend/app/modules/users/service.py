from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.modules.audit import service as audit
from app.modules.auth import service as auth_service
from app.modules.auth.dependencies import Principal
from app.modules.users.models import ACTIVE, SUSPENDED, User
from app.modules.users.permissions import Permission, Role, has_permission
from app.modules.users.schemas import ProfileUpdate


async def update_profile(session: AsyncSession, user: User, data: ProfileUpdate) -> User:
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(user, field, value)
    audit.record(
        session,
        actor_id=user.id,
        action="profile.updated",
        target_type="user",
        target_id=user.id,
        details={"fields": sorted(data.model_dump(exclude_none=True))},  # never the values
    )
    await session.commit()
    await session.refresh(user)
    return user


async def list_users(
    session: AsyncSession, actor: User, *, limit: int, offset: int
) -> tuple[list[User], int]:
    total = await session.scalar(select(func.count()).select_from(User))
    rows = await session.scalars(
        select(User).order_by(User.created_at.desc(), User.id).limit(limit).offset(offset)
    )
    users = list(rows)
    audit.record(
        session,
        actor_id=actor.id,
        action="users.listed",
        target_type="user",
        target_id="*",
        details={"limit": limit, "offset": offset},
    )
    await session.commit()
    return users, total or 0


async def _get(session: AsyncSession, user_id: UUID) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


async def view_user(session: AsyncSession, actor: User, user_id: UUID) -> User:
    user = await _get(session, user_id)
    audit.record(
        session, actor_id=actor.id, action="user.viewed", target_type="user", target_id=user.id
    )
    await session.commit()
    return user


async def _lock_for_management(
    session: AsyncSession, principal: Principal, target_id: UUID
) -> User:
    """Lock actor and target, then check the actor's authority again.

    Without this, an admin who is being suspended could still finish an action already in
    flight. Rows are locked in ID order, so two admins cannot deadlock each other.
    """
    actor_id = principal.user.id
    if actor_id == target_id:
        raise ConflictError("You cannot do this to your own account")
    rows = await session.scalars(
        select(User)
        .where(User.id.in_([actor_id, target_id]))
        .order_by(User.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    users = {user.id: user for user in rows}
    actor = users.get(actor_id)
    if (
        actor is None
        or actor.status != ACTIVE
        or not await auth_service.session_is_live(session, principal.session_id)
    ):
        raise AuthenticationError("Session expired. Log in again.")
    if not has_permission(actor.role, Permission.MANAGE_USERS):
        raise PermissionDeniedError("You do not have permission to do this")
    if target_id not in users:
        raise NotFoundError("User not found")
    return users[target_id]


async def change_role(
    session: AsyncSession, principal: Principal, user_id: UUID, role: Role
) -> User:
    user = await _lock_for_management(session, principal, user_id)
    actor = principal.user
    if role is not Role.STUDENT and user.email_verified_at is None:
        raise ConflictError("The user must verify their email before getting a staff role")
    previous = user.role
    if previous == role.value:
        return user
    user.role = role.value
    await auth_service.revoke_sessions(session, user.id, "role_changed")
    audit.record(
        session,
        actor_id=actor.id,
        action="user.role_changed",
        target_type="user",
        target_id=user.id,
        details={"from": previous, "to": role.value},
    )
    await session.commit()
    await session.refresh(user)
    return user


async def set_suspended(
    session: AsyncSession, principal: Principal, user_id: UUID, *, suspended: bool, reason: str
) -> User:
    user = await _lock_for_management(session, principal, user_id)
    actor = principal.user
    user.status = SUSPENDED if suspended else ACTIVE
    if suspended:
        await auth_service.revoke_sessions(session, user.id, "suspended")
    audit.record(
        session,
        actor_id=actor.id,
        action="user.suspended" if suspended else "user.reactivated",
        target_type="user",
        target_id=user.id,
        details={"reason": reason},
    )
    await session.commit()
    await session.refresh(user)
    return user


def active_user_ids() -> Select[UUID]:
    """For other modules to hide content belonging to suspended accounts."""
    return select(User.id).where(User.status == ACTIVE)
