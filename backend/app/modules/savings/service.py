"""Every query is scoped to the owner. Changes to a plan lock its row first."""

import calendar
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.modules.financial_profiles import service as profiles
from app.modules.intelligence import engine
from app.modules.payments.jobs import refresh_job
from app.modules.savings import domain
from app.modules.savings.domain import Cadence, Evidence, PlanStatus, Schedule
from app.modules.savings.models import SavingsContribution, SavingsPlan
from app.modules.savings.schemas import (
    ContributionCreate,
    ContributionView,
    Overview,
    PlanCreate,
    PlanUpdate,
    PlanView,
    Progress,
)
from app.modules.users.models import User
from app.shared.money import ZERO, quantize

MAX_PLANS = 50
MAX_CONTRIBUTIONS = 2000


@dataclass(frozen=True)
class Totals:
    reported: Decimal = ZERO
    confirmed: Decimal = ZERO
    before_schedule: Decimal = ZERO  # dated before the current schedule started
    today: Decimal = ZERO

    @property
    def recorded(self) -> Decimal:
        return self.reported + self.confirmed


async def totals_for(session: AsyncSession, plan_ids: Sequence[UUID]) -> dict[UUID, Totals]:
    rows = await session.execute(
        select(
            SavingsContribution.plan_id,
            SavingsContribution.evidence,
            func.sum(SavingsContribution.amount),
            func.sum(SavingsContribution.amount).filter(
                SavingsContribution.contributed_on < SavingsPlan.schedule_from
            ),
            func.sum(SavingsContribution.amount).filter(
                SavingsContribution.contributed_on == profiles.lagos_today()
            ),
        )
        .join(SavingsPlan, SavingsPlan.id == SavingsContribution.plan_id)
        .where(SavingsContribution.plan_id.in_(plan_ids), SavingsContribution.voided_at.is_(None))
        .group_by(SavingsContribution.plan_id, SavingsContribution.evidence)
    )
    sums: dict[UUID, dict[str, Decimal]] = {}
    earlier: dict[UUID, Decimal] = {}
    todays: dict[UUID, Decimal] = {}
    for plan_id, evidence, amount, before, on_today in rows:
        todays[plan_id] = todays.get(plan_id, ZERO) + (on_today or ZERO)
        sums.setdefault(plan_id, {})[evidence] = amount
        earlier[plan_id] = earlier.get(plan_id, ZERO) + (before or ZERO)
    return {
        plan_id: Totals(
            quantize(found.get(Evidence.USER_REPORTED, ZERO)),
            quantize(found.get(Evidence.PAYMENT_CONFIRMED, ZERO)),
            quantize(earlier[plan_id]),
            quantize(todays[plan_id]),
        )
        for plan_id, found in sums.items()
    }


async def _totals(session: AsyncSession, plan_id: UUID) -> Totals:
    return (await totals_for(session, [plan_id])).get(plan_id, Totals())


def _schedule(plan: SavingsPlan, totals: Totals) -> Schedule | None:
    if plan.planned_amount is None or plan.cadence is None:
        return None
    return Schedule(
        plan.planned_amount, Cadence(plan.cadence), plan.schedule_from, totals.before_schedule
    )


def view(plan: SavingsPlan, totals: Totals) -> PlanView:
    today = profiles.lagos_today()
    target = quantize(plan.target_amount)
    base = engine.savings_progress(target, totals.recorded, plan.target_date, today)
    confirmed = engine.savings_progress(target, totals.confirmed, plan.target_date, today)
    remaining = domain.remaining_to(target, totals.recorded)
    active = plan.status == PlanStatus.ACTIVE
    schedule = _schedule(plan, totals) if active else None
    expected = domain.expected_by(schedule, target, today) if schedule else None
    # Once today's amount is in, the next one to come is after today.
    covered = schedule is not None and totals.today >= schedule.amount
    next_from = today + timedelta(days=1) if covered else today
    return PlanView(
        id=plan.id,
        name=plan.name,
        status=plan.status,
        target_amount=str(target),
        target_date=plan.target_date,
        planned_amount=None if plan.planned_amount is None else str(quantize(plan.planned_amount)),
        cadence=plan.cadence,
        schedule_from=plan.schedule_from,
        created_at=plan.created_at,
        progress=Progress(
            reported=str(totals.reported),
            payment_confirmed=str(totals.confirmed),
            total_recorded=str(totals.recorded),
            remaining=str(quantize(remaining)),
            percent_recorded=str(base.percent),
            percent_confirmed=str(confirmed.percent),
            days_left=base.days_left,
            needed_per_week=str(base.needed_per_week)
            if active and base.needed_per_week is not None
            else None,
            expected_by_now=None if expected is None else str(expected),
            behind_by=None
            if expected is None
            else str(quantize(max(expected - totals.recorded, ZERO))),
            projected_completion=domain.projected_completion(schedule, remaining, next_from)
            if schedule
            else None,
        ),
    )


def contribution_view(row: SavingsContribution) -> ContributionView:
    return ContributionView(
        id=row.id,
        plan_id=row.plan_id,
        amount=str(quantize(row.amount)),
        contributed_on=row.contributed_on,
        evidence=row.evidence,
        note=row.note,
        voided=row.voided_at is not None,
        created_at=row.created_at,
    )


async def get_plan(
    session: AsyncSession, user_id: UUID, plan_id: UUID, *, lock: bool = False
) -> SavingsPlan:
    statement = select(SavingsPlan).where(SavingsPlan.id == plan_id, SavingsPlan.user_id == user_id)
    if lock:
        statement = statement.with_for_update()
    plan: SavingsPlan | None = await session.scalar(statement)
    if plan is None:
        raise NotFoundError("Savings plan not found")
    return plan


async def show(session: AsyncSession, plan: SavingsPlan) -> PlanView:
    return view(plan, await _totals(session, plan.id))


async def list_plans(
    session: AsyncSession,
    user_id: UUID,
    *,
    status: PlanStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[PlanView], int]:
    conditions = [SavingsPlan.user_id == user_id]
    if status:
        conditions.append(SavingsPlan.status == status.value)
    total = await session.scalar(select(func.count()).select_from(SavingsPlan).where(*conditions))
    plans = list(
        await session.scalars(
            select(SavingsPlan)
            .where(*conditions)
            .order_by(SavingsPlan.created_at.desc(), SavingsPlan.id)
            .limit(limit)
            .offset(offset)
        )
    )
    sums = await totals_for(session, [p.id for p in plans])
    return [view(p, sums.get(p.id, Totals())) for p in plans], total or 0


def _future(target_date: date) -> None:
    if target_date <= profiles.lagos_today():
        raise AppError("target_date must be after today")


async def create_plan(session: AsyncSession, user: User, data: PlanCreate) -> PlanView:
    _future(data.target_date)
    await session.execute(select(User.id).where(User.id == user.id).with_for_update())
    count = await session.scalar(
        select(func.count()).select_from(SavingsPlan).where(SavingsPlan.user_id == user.id)
    )
    if (count or 0) >= MAX_PLANS:
        raise ConflictError(f"You can keep at most {MAX_PLANS} savings plans")
    today = profiles.lagos_today()
    start = data.start_date or today
    if start < today:
        raise AppError("start_date cannot be in the past")
    plan = SavingsPlan(
        user_id=user.id,
        schedule_from=start,
        status=PlanStatus.ACTIVE.value,
        **data.model_dump(exclude={"start_date"}),
    )
    session.add(plan)
    session.add(refresh_job(plan.user_id))
    await session.commit()
    await session.refresh(plan)
    return view(plan, Totals())


def _restart_schedule(plan: SavingsPlan) -> None:
    """Judge the plan from today on. A contribution made today counts towards today."""
    plan.schedule_from = max(profiles.lagos_today(), plan.schedule_from)


async def update_plan(
    session: AsyncSession, user_id: UUID, plan_id: UUID, data: PlanUpdate
) -> PlanView:
    plan = await get_plan(session, user_id, plan_id, lock=True)
    if plan.status not in domain.OPEN:
        raise ConflictError("A completed or cancelled plan cannot be changed")
    sent = data.model_dump(exclude_unset=True)
    if any(v is None and k not in ("planned_amount", "cadence") for k, v in sent.items()):
        raise AppError("Only planned_amount and cadence can be set to null")
    amount = sent.get("planned_amount", plan.planned_amount)
    cadence = sent.get("cadence", plan.cadence)
    if (amount is None) != (cadence is None):
        raise AppError("planned_amount and cadence must be set or removed together")
    if "target_date" in sent:
        _future(sent["target_date"])
    rescheduled = amount != plan.planned_amount or cadence != plan.cadence
    for field, value in sent.items():
        setattr(plan, field, value)
    if rescheduled:
        _restart_schedule(plan)
    session.add(refresh_job(plan.user_id))
    await session.commit()
    await session.refresh(plan)
    return await show(session, plan)


async def change_status(
    session: AsyncSession, user_id: UUID, plan_id: UUID, new: PlanStatus
) -> PlanView:
    plan = await get_plan(session, user_id, plan_id, lock=True)
    current = PlanStatus(plan.status)
    if current is new:  # a repeated request is not an error
        return await show(session, plan)
    if not domain.can_move(current, new):
        raise ConflictError(f"A {current.value} plan cannot become {new.value}")
    if (
        new is PlanStatus.COMPLETED
        and (await _totals(session, plan.id)).recorded < plan.target_amount
    ):
        raise ConflictError("The recorded contributions have not reached the target")
    if new is PlanStatus.ACTIVE:
        _restart_schedule(plan)
    plan.status = new.value
    session.add(refresh_job(plan.user_id))
    await session.commit()
    await session.refresh(plan)
    return await show(session, plan)


async def _by_key(session: AsyncSession, user_id: UUID, key: str) -> SavingsContribution | None:
    result: SavingsContribution | None = await session.scalar(
        select(SavingsContribution).where(
            SavingsContribution.user_id == user_id, SavingsContribution.idempotency_key == key
        )
    )
    return result


def _replay(
    row: SavingsContribution, plan_id: UUID, data: ContributionCreate
) -> SavingsContribution:
    same = (
        row.plan_id == plan_id
        and row.amount == data.amount
        and row.note == data.note
        and data.contributed_on in (None, row.contributed_on)
    )
    if not same:
        raise ConflictError("This Idempotency-Key was already used for a different contribution")
    return row


async def report_contribution(
    session: AsyncSession, user_id: UUID, plan_id: UUID, data: ContributionCreate, key: str
) -> SavingsContribution:
    """Record what the user says they set aside. It is never marked as confirmed."""
    plan = await get_plan(session, user_id, plan_id, lock=True)
    # A retry gets the original back, even if the plan has since closed.
    if existing := await _by_key(session, user_id, key):
        return _replay(existing, plan_id, data)
    if plan.status not in domain.OPEN:
        raise ConflictError("Contributions cannot be added to a completed or cancelled plan")
    day = data.contributed_on or profiles.lagos_today()
    if day > profiles.lagos_today():
        raise AppError("A contribution cannot be dated in the future")
    count = await session.scalar(
        select(func.count())
        .select_from(SavingsContribution)
        .where(SavingsContribution.plan_id == plan.id)
    )
    if (count or 0) >= MAX_CONTRIBUTIONS:
        raise ConflictError("This plan has reached its contribution limit")
    row = SavingsContribution(
        plan_id=plan.id,
        user_id=user_id,
        amount=data.amount,
        contributed_on=day,
        note=data.note,
        evidence=Evidence.USER_REPORTED.value,
        idempotency_key=key,
    )
    session.add(row)
    try:
        session.add(refresh_job(plan.user_id))
        await session.commit()
    except IntegrityError:  # the same key arrived for another plan at the same moment
        await session.rollback()
        existing = await _by_key(session, user_id, key)
        if existing is None:
            raise
        return _replay(existing, plan_id, data)
    await session.refresh(row)
    return row


async def void_contribution(
    session: AsyncSession, user_id: UUID, plan_id: UUID, contribution_id: UUID
) -> SavingsContribution:
    plan = await get_plan(session, user_id, plan_id, lock=True)
    row: SavingsContribution | None = await session.scalar(
        select(SavingsContribution).where(
            SavingsContribution.id == contribution_id, SavingsContribution.plan_id == plan.id
        )
    )
    if row is None:
        raise NotFoundError("Contribution not found")
    if row.evidence != Evidence.USER_REPORTED:
        raise ConflictError("A payment-confirmed contribution cannot be voided")
    if row.voided_at is None:
        if plan.status not in domain.OPEN:
            raise ConflictError("The history of a completed or cancelled plan is final")
        row.voided_at = datetime.now(UTC)
        session.add(refresh_job(plan.user_id))
        await session.commit()
        await session.refresh(row)
    return row


async def history(
    session: AsyncSession, user_id: UUID, *, plan_id: UUID | None, limit: int, offset: int
) -> tuple[list[SavingsContribution], int]:
    conditions = [SavingsContribution.user_id == user_id]
    if plan_id:
        await get_plan(session, user_id, plan_id)
        conditions.append(SavingsContribution.plan_id == plan_id)
    total = await session.scalar(
        select(func.count()).select_from(SavingsContribution).where(*conditions)
    )
    rows = await session.scalars(
        select(SavingsContribution)
        .where(*conditions)
        .order_by(
            SavingsContribution.contributed_on.desc(),
            SavingsContribution.created_at.desc(),
            SavingsContribution.id,
        )
        .limit(limit)
        .offset(offset)
    )
    return list(rows), total or 0


async def overview(session: AsyncSession, user_id: UUID) -> Overview:
    """Do this month's planned contributions fit in what is left over?"""
    today = profiles.lagos_today()
    last = date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])
    plans = list(
        await session.scalars(
            select(SavingsPlan).where(
                SavingsPlan.user_id == user_id, SavingsPlan.status == PlanStatus.ACTIVE.value
            )
        )
    )
    sums = await totals_for(session, [p.id for p in plans])
    planned = ZERO
    for plan in plans:
        totals = sums.get(plan.id, Totals())
        schedule = _schedule(plan, totals)
        if schedule and totals.recorded < plan.target_amount:  # reached goals need no more
            planned += domain.planned_between(schedule, today.replace(day=1), last)
    entries = await profiles.entries_for(session, user_id)
    preferences = await profiles.get_preferences(session, user_id)
    summary = engine.month_summary(
        entries, today.year, today.month, frozenset(preferences.declared_none), today
    )
    available = summary.available_to_save
    return Overview(
        month=today.strftime("%Y-%m"),
        active_plans=len(plans),
        planned_this_month=str(quantize(planned)),
        available_to_save=None if available is None else str(available),
        plan_fits=None if available is None else planned <= available,
    )
