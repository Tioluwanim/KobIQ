"""Nothing is visible to students until a moderator approves that exact version."""

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.modules.audit import service as audit
from app.modules.financial_profiles.service import lagos_today
from app.modules.opportunities.domain import OWNER_OPEN, Category, ReportStatus, Status
from app.modules.opportunities.models import Opportunity, OpportunityReport
from app.modules.opportunities.schemas import (
    Approve,
    OpportunityCreate,
    OpportunityUpdate,
    OwnOpportunity,
    PublicOpportunity,
    ReportCreate,
    StaffOpportunity,
)
from app.modules.users.models import User
from app.modules.users.service import active_user_ids
from app.shared.money import quantize

MAX_PENDING = 5
MAX_LIVE = 30  # not yet removed or withdrawn
MAX_OPEN_REPORTS = 20
_NULLABLE = ("opens_on", "closes_on", "fee_amount", "financial_requirements")


def _is_open(row: Opportunity, today: date) -> bool:
    return (row.opens_on is None or row.opens_on <= today) and (
        row.closes_on is None or row.closes_on >= today
    )


def _fields(row: Opportunity) -> dict[str, Any]:
    names = [
        n for n in PublicOpportunity.model_fields if n not in ("currency", "notice", "is_open")
    ]
    data = {n: getattr(row, n) for n in names}
    data["fee_amount"] = None if row.fee_amount is None else str(quantize(row.fee_amount))
    data["is_open"] = row.status == Status.PUBLISHED and _is_open(row, lagos_today())
    return data


def public_view(row: Opportunity) -> PublicOpportunity:
    return PublicOpportunity(**_fields(row))


def own_view(row: Opportunity) -> OwnOpportunity:
    return OwnOpportunity(
        **_fields(row),
        status=row.status,
        version=row.version,
        moderation_note=row.moderation_note,
    )


async def staff_views(session: AsyncSession, rows: list[Opportunity]) -> list[StaffOpportunity]:
    counted = await session.execute(
        select(OpportunityReport.opportunity_id, func.count())
        .where(
            OpportunityReport.opportunity_id.in_([r.id for r in rows]),
            OpportunityReport.status == ReportStatus.OPEN.value,
        )
        .group_by(OpportunityReport.opportunity_id)
    )
    reports = {opportunity_id: count for opportunity_id, count in counted}
    return [
        StaffOpportunity(
            **own_view(r).model_dump(),
            submitted_by=r.submitted_by,
            open_reports=reports.get(r.id, 0),
        )
        for r in rows
    ]


def _visible() -> list[ColumnElement[bool]]:
    return [
        Opportunity.status == Status.PUBLISHED.value,
        Opportunity.submitted_by.in_(active_user_ids()),
    ]


async def _page(
    session: AsyncSession,
    conditions: list[ColumnElement[bool]],
    order: Any,
    *,
    limit: int,
    offset: int,
) -> tuple[list[Opportunity], int]:
    total = await session.scalar(select(func.count()).select_from(Opportunity).where(*conditions))
    rows = await session.scalars(
        select(Opportunity)
        .where(*conditions)
        .order_by(order, Opportunity.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def search(
    session: AsyncSession,
    *,
    query: str | None,
    category: Category | None,
    include_closed: bool,
    free_only: bool,
    limit: int,
    offset: int,
) -> tuple[list[Opportunity], int]:
    conditions = _visible()
    if query and query.strip():
        # The user's % and _ are matched literally.
        term = query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{term}%"
        conditions.append(
            or_(
                *(
                    column.ilike(pattern, escape="\\")
                    for column in (
                        Opportunity.title,
                        Opportunity.description,
                        Opportunity.organiser,
                    )
                )
            )
        )
    if category:
        conditions.append(Opportunity.category == category.value)
    if not include_closed:
        conditions.append(
            or_(Opportunity.closes_on.is_(None), Opportunity.closes_on >= lagos_today())
        )
    if free_only:
        conditions.append(Opportunity.fee_amount.is_(None))
        conditions.append(Opportunity.financial_requirements.is_(None))
    order = Opportunity.published_at.desc()
    return await _page(session, conditions, order, limit=limit, offset=offset)


async def get_published(
    session: AsyncSession, opportunity_id: UUID, *, lock: bool = False
) -> Opportunity:
    statement = select(Opportunity).where(Opportunity.id == opportunity_id, *_visible())
    if lock:
        statement = statement.with_for_update()
    row: Opportunity | None = await session.scalar(statement)
    if row is None:
        raise NotFoundError("Opportunity not found")
    return row


async def _get(
    session: AsyncSession, opportunity_id: UUID, *, owner: UUID | None = None, lock: bool = False
) -> Opportunity:
    statement = select(Opportunity).where(Opportunity.id == opportunity_id)
    if owner:
        statement = statement.where(Opportunity.submitted_by == owner)
    if lock:
        statement = statement.with_for_update()
    row: Opportunity | None = await session.scalar(statement)
    if row is None:
        raise NotFoundError("Opportunity not found")
    return row


async def get_own(session: AsyncSession, user_id: UUID, opportunity_id: UUID) -> Opportunity:
    return await _get(session, opportunity_id, owner=user_id)


async def get_any(session: AsyncSession, opportunity_id: UUID) -> Opportunity:
    return await _get(session, opportunity_id)


async def list_own(
    session: AsyncSession, user_id: UUID, *, limit: int, offset: int
) -> tuple[list[Opportunity], int]:
    conditions = [Opportunity.submitted_by == user_id]
    order = Opportunity.created_at.desc()
    return await _page(session, conditions, order, limit=limit, offset=offset)


async def queue(
    session: AsyncSession, status: Status, *, limit: int, offset: int
) -> tuple[list[Opportunity], int]:
    conditions = [Opportunity.status == status.value]
    order = Opportunity.updated_at.asc()  # longest waiting first
    return await _page(session, conditions, order, limit=limit, offset=offset)


async def _count(session: AsyncSession, user_id: UUID, *statuses: Status) -> int:
    count = await session.scalar(
        select(func.count())
        .select_from(Opportunity)
        .where(
            Opportunity.submitted_by == user_id,
            Opportunity.status.in_([s.value for s in statuses]),
        )
    )
    return count or 0


async def _lock_user(session: AsyncSession, user_id: UUID) -> None:
    await session.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


async def _check_pending_room(session: AsyncSession, user_id: UUID) -> None:
    if await _count(session, user_id, Status.PENDING_REVIEW) >= MAX_PENDING:
        raise ConflictError(f"You already have {MAX_PENDING} listings waiting for review")


def _check_dates(opens_on: date | None, closes_on: date | None) -> None:
    if closes_on and closes_on < lagos_today():
        raise AppError("closes_on cannot be in the past")
    if opens_on and closes_on and closes_on < opens_on:
        raise AppError("closes_on cannot be before opens_on")


async def submit(session: AsyncSession, user_id: UUID, data: OpportunityCreate) -> Opportunity:
    _check_dates(data.opens_on, data.closes_on)
    await _lock_user(session, user_id)
    await _check_pending_room(session, user_id)
    if await _count(session, user_id, *OWNER_OPEN) >= MAX_LIVE:
        raise ConflictError(f"You can keep at most {MAX_LIVE} listings; withdraw one first")
    row = Opportunity(submitted_by=user_id, status=Status.PENDING_REVIEW.value, **data.model_dump())
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


async def edit(
    session: AsyncSession, user_id: UUID, opportunity_id: UUID, data: OpportunityUpdate
) -> Opportunity:
    # User first, then the listing: every path takes the two locks in this order.
    await _lock_user(session, user_id)
    row = await _get(session, opportunity_id, owner=user_id, lock=True)
    if row.status not in OWNER_OPEN:
        raise ConflictError("A removed or withdrawn listing cannot be changed")
    sent = data.model_dump(exclude_unset=True)
    if any(v is None and k not in _NULLABLE for k, v in sent.items()):
        raise AppError("Required fields cannot be set to null")
    changed = {k: v for k, v in sent.items() if getattr(row, k) != v}
    if not changed:
        return row
    _check_dates(changed.get("opens_on", row.opens_on), changed.get("closes_on", row.closes_on))
    if row.status != Status.PENDING_REVIEW:
        await _check_pending_room(session, user_id)
    for field, value in changed.items():
        setattr(row, field, value)
    row.status = Status.PENDING_REVIEW.value
    row.version += 1
    row.organiser_verified = False  # what was verified may no longer be what is shown
    row.verification_note = None
    row.moderation_note = None
    row.published_at = None
    await session.commit()
    await session.refresh(row)
    return row


async def withdraw(session: AsyncSession, user_id: UUID, opportunity_id: UUID) -> Opportunity:
    row = await _get(session, opportunity_id, owner=user_id, lock=True)
    if row.status == Status.WITHDRAWN:
        return row
    if row.status not in OWNER_OPEN:
        raise ConflictError("This listing was removed by a moderator")
    row.status = Status.WITHDRAWN.value
    await session.commit()
    await session.refresh(row)
    return row


async def report(
    session: AsyncSession, user_id: UUID, opportunity_id: UUID, data: ReportCreate
) -> None:
    """Reporting the same listing again while the report is open changes nothing."""
    await _lock_user(session, user_id)
    # Locked so a report cannot slip in while the listing is being removed.
    row = await get_published(session, opportunity_id, lock=True)
    if row.submitted_by == user_id:
        raise ConflictError("This is your own listing; you can withdraw it")
    open_reports = await session.scalars(
        select(OpportunityReport.opportunity_id).where(
            OpportunityReport.reporter_id == user_id,
            OpportunityReport.status == ReportStatus.OPEN.value,
        )
    )
    reported = list(open_reports)
    if row.id in reported:
        return
    if len(reported) >= MAX_OPEN_REPORTS:
        raise ConflictError("You have too many reports waiting for review")
    session.add(
        OpportunityReport(
            opportunity_id=row.id,
            reporter_id=user_id,
            opportunity_version=row.version,
            reason=data.reason.value,
            details=data.details,
        )
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()


def _snapshot(row: Opportunity) -> dict[str, Any]:
    """What students were shown, kept in the append-only log for disputes."""
    return public_view(row).model_dump(mode="json", exclude={"notice", "currency", "is_open"})


def _check_reviewed(row: Opportunity, version: int) -> None:
    if row.status != Status.PENDING_REVIEW:
        raise ConflictError(f"This listing is {row.status}, not waiting for review")
    if row.version != version:
        raise ConflictError("The listing changed after you opened it; review it again")


async def approve(
    session: AsyncSession, actor_id: UUID, opportunity_id: UUID, data: Approve
) -> Opportunity:
    row = await _get(session, opportunity_id, lock=True)
    _check_reviewed(row, data.version)
    if data.organiser_verified != bool(data.verification_note):
        raise AppError("Give a verification_note exactly when organiser_verified is true")
    if row.category == Category.VERIFIED_VENDOR and not data.organiser_verified:
        raise ConflictError("A verified vendor listing needs the organiser to be verified")
    if row.closes_on and row.closes_on < lagos_today():
        raise ConflictError("The closing date has passed")
    row.status = Status.PUBLISHED.value
    row.organiser_verified = data.organiser_verified
    row.verification_note = data.verification_note
    row.moderation_note = None
    row.published_at = datetime.now(UTC)
    await session.flush()
    audit.record(
        session,
        actor_id=actor_id,
        action="opportunity.approved",
        target_type="opportunity",
        target_id=row.id,
        details={
            "version": row.version,
            "own_listing": row.submitted_by == actor_id,
            "published": _snapshot(row),
        },
    )
    await session.commit()
    await session.refresh(row)
    return row


async def reject(
    session: AsyncSession, actor_id: UUID, opportunity_id: UUID, version: int, reason: str
) -> Opportunity:
    row = await _get(session, opportunity_id, lock=True)
    _check_reviewed(row, version)
    row.status = Status.REJECTED.value
    row.moderation_note = reason
    audit.record(
        session,
        actor_id=actor_id,
        action="opportunity.rejected",
        target_type="opportunity",
        target_id=row.id,
        details={"version": version, "reason": reason},
    )
    await session.commit()
    await session.refresh(row)
    return row


async def remove(
    session: AsyncSession, actor_id: UUID, opportunity_id: UUID, reason: str
) -> Opportunity:
    """Take a listing down for good. Also works on an edit waiting for review."""
    row = await _get(session, opportunity_id, lock=True)
    if row.status != Status.REMOVED:
        row.status = Status.REMOVED.value
        row.moderation_note = reason
        audit.record(
            session,
            actor_id=actor_id,
            action="opportunity.removed",
            target_type="opportunity",
            target_id=row.id,
            details={"version": row.version, "reason": reason},
        )
    await session.execute(
        update(OpportunityReport)
        .where(
            OpportunityReport.opportunity_id == row.id,
            OpportunityReport.status == ReportStatus.OPEN.value,
        )
        .values(status=ReportStatus.ACTIONED.value, resolved_by=actor_id, resolved_at=func.now())
    )
    await session.commit()
    await session.refresh(row)
    return row


async def list_reports(
    session: AsyncSession, status: ReportStatus, *, limit: int, offset: int
) -> tuple[list[OpportunityReport], int]:
    condition = OpportunityReport.status == status.value
    total = await session.scalar(
        select(func.count()).select_from(OpportunityReport).where(condition)
    )
    rows = await session.scalars(
        select(OpportunityReport)
        .where(condition)
        .order_by(OpportunityReport.created_at, OpportunityReport.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def resolve_report(
    session: AsyncSession, actor_id: UUID, report_id: UUID, action: str, reason: str
) -> OpportunityReport:
    found: OpportunityReport | None = await session.get(OpportunityReport, report_id)
    if found is None:
        raise NotFoundError("Report not found")
    # Listing first, then report: the same order as remove().
    await _get(session, found.opportunity_id, lock=True)
    await session.refresh(found, with_for_update=True)
    if found.status != ReportStatus.OPEN:
        raise ConflictError("This report was already resolved")
    audit.record(
        session,
        actor_id=actor_id,
        action="opportunity.report_resolved",
        target_type="opportunity_report",
        target_id=found.id,
        details={"decision": action, "reason": reason},
    )
    if action == "remove":
        await remove(session, actor_id, found.opportunity_id, reason)
    else:
        found.status = ReportStatus.DISMISSED.value
        found.resolved_by = actor_id
        found.resolved_at = datetime.now(UTC)
        await session.commit()
    await session.refresh(found)
    return found
