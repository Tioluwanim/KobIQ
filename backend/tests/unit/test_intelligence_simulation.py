from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.modules.intelligence.api.routes import SimulationChange
from app.modules.intelligence.simulation.service import _apply_changes


def test_simulation_change_dates_are_normalized_before_application() -> None:
    change = SimulationChange(
        type="one_off_expense",
        amount=Decimal("125.50"),
        date=date(2026, 12, 1),
    ).model_dump(mode="json", by_alias=True, exclude_none=True)

    entries, applied = _apply_changes([], [change], today=date(2026, 12, 16))

    assert entries[0].start == date(2026, 12, 1)
    assert entries[0].amount == Decimal("125.50")
    assert applied[0]["status"] == "applied"


@pytest.mark.parametrize("factor", ["NaN", "Infinity", "-0.1", "10.1"])
def test_simulation_rejects_nonfinite_or_out_of_range_scale_factor(factor: str) -> None:
    with pytest.raises(ValidationError):
        SimulationChange(
            type="scale_category_spend",
            category="food",
            factor=factor,
        )


def test_simulation_rejects_dates_in_reverse_order() -> None:
    with pytest.raises(ValidationError, match="end_date cannot be before start_date"):
        SimulationChange(
            type="add_record",
            kind="expense",
            amount=Decimal("10"),
            frequency="monthly",
            start_date=date(2026, 12, 31),
            end_date=date(2026, 12, 1),
        )
