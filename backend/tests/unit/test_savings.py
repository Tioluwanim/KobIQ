import random
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.modules.savings.domain import (
    Cadence,
    PlanStatus,
    Schedule,
    can_move,
    expected_by,
    planned_between,
    projected_completion,
)

TODAY = date(2026, 12, 13)


def plan(cadence: Cadence, start: date = TODAY, amount: str = "1000") -> Schedule:
    return Schedule(Decimal(amount), cadence, start, Decimal("0.00"))


def test_todays_contribution_is_not_yet_late() -> None:
    assert expected_by(plan(Cadence.WEEKLY), Decimal(10000), TODAY) == 0
    assert expected_by(plan(Cadence.WEEKLY), Decimal(10000), TODAY + timedelta(1)) == 1000
    assert expected_by(plan(Cadence.DAILY), Decimal(2500), TODAY + timedelta(30)) == 2500


def test_baseline_carries_what_was_saved_before_a_restart() -> None:
    restarted = Schedule(Decimal(100), Cadence.DAILY, TODAY, Decimal(700))
    assert expected_by(restarted, Decimal(10000), TODAY + timedelta(2)) == 900


def test_planned_this_month() -> None:
    first, last = date(2026, 12, 1), date(2026, 12, 31)
    assert planned_between(plan(Cadence.WEEKLY), first, last) == 3000  # 13, 20, 27
    assert planned_between(plan(Cadence.MONTHLY, date(2027, 1, 1)), first, last) == 0


@pytest.mark.parametrize("cadence", list(Cadence))
def test_projection_is_the_first_date_that_reaches_the_target(cadence: Cadence) -> None:
    rng = random.Random(7)  # noqa: S311 - reproducible test data
    for _ in range(300):
        start = TODAY + timedelta(days=rng.randrange(-200, 60))
        schedule = plan(cadence, start)
        needed = rng.randrange(1, 30)
        remaining = Decimal(1000 * needed - rng.randrange(1000))
        done = projected_completion(schedule, remaining, TODAY)
        assert done is not None and done >= TODAY
        assert planned_between(schedule, TODAY, done) == 1000 * needed
        assert planned_between(schedule, TODAY, done - timedelta(1)) == 1000 * (needed - 1)


def test_hopeless_or_finished_plans_have_no_projection() -> None:
    assert projected_completion(plan(Cadence.DAILY, amount="0.01"), Decimal(10**8), TODAY) is None
    assert projected_completion(plan(Cadence.MONTHLY, amount="1"), Decimal(10**8), TODAY) is None
    assert projected_completion(plan(Cadence.DAILY), Decimal(0), TODAY) is None


def test_completed_and_cancelled_are_final() -> None:
    for final in (PlanStatus.COMPLETED, PlanStatus.CANCELLED):
        assert not any(can_move(final, other) for other in PlanStatus)
    assert can_move(PlanStatus.ACTIVE, PlanStatus.PAUSED)
    assert can_move(PlanStatus.PAUSED, PlanStatus.ACTIVE)
