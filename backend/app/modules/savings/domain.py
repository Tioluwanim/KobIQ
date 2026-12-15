"""Savings rules. Plans are for planning and tracking: KobIQ holds none of the money."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal
from enum import StrEnum

from app.modules.financial_profiles.domain import Frequency, Kind
from app.modules.intelligence.engine import Entry, add_months, occurrences
from app.shared.money import ZERO, quantize


class PlanStatus(StrEnum):
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Evidence(StrEnum):
    USER_REPORTED = "USER_REPORTED"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"  # written only by the server, from Phase 8


class Cadence(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


_TRANSITIONS: dict[PlanStatus, frozenset[PlanStatus]] = {
    PlanStatus.ACTIVE: frozenset({PlanStatus.PAUSED, PlanStatus.COMPLETED, PlanStatus.CANCELLED}),
    PlanStatus.PAUSED: frozenset({PlanStatus.ACTIVE, PlanStatus.COMPLETED, PlanStatus.CANCELLED}),
    PlanStatus.COMPLETED: frozenset(),
    PlanStatus.CANCELLED: frozenset(),
}
OPEN = (PlanStatus.ACTIVE, PlanStatus.PAUSED)


def can_move(current: PlanStatus, new: PlanStatus) -> bool:
    return new in _TRANSITIONS[current]


@dataclass(frozen=True)
class Schedule:
    """Planned contributions from `start`, on top of `baseline` already recorded then."""

    amount: Decimal
    cadence: Cadence
    start: date
    baseline: Decimal


def _dates(schedule: Schedule, first: date, last: date) -> int:
    entry = Entry(
        Kind.EXPENSE,
        "plan",
        "savings",
        schedule.amount,
        Frequency(schedule.cadence.value),
        schedule.start,
    )
    return sum(1 for _ in occurrences(entry, first, last))


def expected_by(schedule: Schedule, target: Decimal, today: date) -> Decimal:
    """What the plan called for before today. Today's contribution is not yet late."""
    count = _dates(schedule, schedule.start, today - timedelta(days=1))
    return quantize(min(schedule.baseline + schedule.amount * count, target))


def planned_between(schedule: Schedule, first: date, last: date) -> Decimal:
    return quantize(schedule.amount * _dates(schedule, first, last))


_MAX_PROJECTION = timedelta(days=3653)


def projected_completion(schedule: Schedule, remaining: Decimal, today: date) -> date | None:
    """When the schedule reaches the target if every future contribution is made."""
    if remaining <= 0:
        return None
    needed = int((remaining / schedule.amount).to_integral_value(rounding=ROUND_CEILING))
    first = max(today, schedule.start)
    if schedule.cadence is not Cadence.MONTHLY:
        step = 1 if schedule.cadence is Cadence.DAILY else 7
        offset = (first - schedule.start).days
        next_date = schedule.start + timedelta(days=(offset + step - 1) // step * step)
        span = step * (needed - 1)
        if span > _MAX_PROJECTION.days:
            return None
        return next_date + timedelta(days=span)
    index = (first.year - schedule.start.year) * 12 + first.month - schedule.start.month
    if add_months(schedule.start, index) < first:
        index += 1
    if needed > 121:
        return None
    return add_months(schedule.start, index + needed - 1)


def remaining_to(target: Decimal, recorded: Decimal) -> Decimal:
    return max(target - recorded, ZERO)
