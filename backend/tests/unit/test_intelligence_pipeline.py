from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.intelligence.normalization.financial_records import FinancialEvent
from app.modules.intelligence.pipeline.service import _payment_event, _profile_event


def _event(**overrides: object) -> FinancialEvent:
    values: dict[str, object] = {
        "user_id": uuid4(),
        "source_id": "user.financial_records",
        "source_kind": "USER",
        "event_type": "EXPENSE",
        "amount": Decimal("12.50"),
        "currency": "NGN",
        "status": "PROFILE_ASSERTION",
        "verification_status": "USER_REPORTED",
        "idempotency_key": "test-key",
    }
    values.update(overrides)
    return FinancialEvent(**values)


def test_unknown_event_amount_remains_unknown() -> None:
    event = _event(amount=None, currency=None)

    assert event.amount is None
    assert event.currency is None


def test_known_amount_requires_explicit_currency() -> None:
    with pytest.raises(ValidationError, match="currency is required"):
        _event(currency=None)


def test_event_timestamps_must_be_timezone_aware() -> None:
    with pytest.raises(ValidationError, match="must include a timezone"):
        _event(recorded_at=datetime(2026, 12, 16, 10, 0))


def test_recurring_profile_expense_is_not_materialized_as_a_transaction() -> None:
    now = datetime.now(UTC)
    record = SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        kind="expense",
        frequency="monthly",
        verification_status="USER_REPORTED",
        confirmed_at=now,
        amount=Decimal("1000.00"),
        currency="NGN",
        name="Rent",
        category="housing",
        start_date=now.date(),
        end_date=None,
        source="user",
    )

    event = _profile_event(record)

    assert event.event_type == "RECURRING_EXPENSE"
    assert event.occurred_at is None
    assert event.status == "PROFILE_ASSERTION"
    assert event.provenance["record_semantics"] == "profile_assertion_not_transaction"


def test_commitment_has_no_cashflow_direction() -> None:
    now = datetime.now(UTC)
    record = SimpleNamespace(
        id=uuid4(),
        user_id=uuid4(),
        kind="commitment",
        frequency="monthly",
        verification_status="USER_REPORTED",
        confirmed_at=now - timedelta(minutes=1),
        amount=Decimal("250.00"),
        currency="NGN",
        name="School dues",
        category="education",
        start_date=now.date(),
        end_date=None,
        source="user",
    )

    event = _profile_event(record)

    assert event.event_type == "COMMITMENT"
    assert event.direction is None


def test_payment_order_state_is_preserved_without_inventing_cash_direction() -> None:
    now = datetime.now(UTC)
    payment = SimpleNamespace(
        user_id=uuid4(),
        id=uuid4(),
        status="PENDING",
        completed_at=None,
        updated_at=now,
        amount=Decimal("1000.00"),
        currency="NGN",
        description="Payment",
        order_type="bill",
        provider_name="novac",
        provider_reference="provider-ref",
    )

    event = _payment_event(payment)

    assert event.status == "PENDING"
    assert event.direction is None
    assert event.verification_status == "PLATFORM_REPORTED"


def test_refunded_payment_is_not_counted_as_a_succeeded_outflow() -> None:
    now = datetime.now(UTC)
    payment = SimpleNamespace(
        user_id=uuid4(),
        id=uuid4(),
        status="REFUNDED",
        completed_at=now,
        updated_at=now,
        amount=Decimal("1000.00"),
        currency="NGN",
        description="Refunded payment",
        order_type="bill",
        provider_name="novac",
        provider_reference="provider-ref",
    )

    event = _payment_event(payment)

    assert event.event_type == "REFUND"
    assert event.direction is None
    assert event.amount is None
    assert event.verification_status == "PLATFORM_CONFIRMED"
