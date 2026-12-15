from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.context import request_id_var
from app.core.logging import redact
from app.modules.audit.models import AuditLog


def record(
    session: AsyncSession,
    *,
    actor_id: UUID | None,
    action: str,
    target_type: str,
    target_id: UUID | str,
    details: dict[str, Any] | None = None,
) -> None:
    """Add an entry to the caller's transaction, so it commits or fails with the action."""
    session.add(
        AuditLog(
            actor_user_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=str(target_id),
            details=redact(details or {}),
            request_id=request_id_var.get(),
        )
    )


async def list_entries(
    session: AsyncSession, *, limit: int, offset: int
) -> tuple[list[AuditLog], int]:
    total = await session.scalar(select(func.count()).select_from(AuditLog))
    rows = await session.scalars(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc(), AuditLog.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0
