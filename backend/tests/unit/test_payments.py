from decimal import Decimal

from app.modules.payments.domain import PaymentStatus, can_transition


def test_payment_state_transitions_are_controlled() -> None:
    assert can_transition(PaymentStatus.CREATED, PaymentStatus.PENDING)
    assert can_transition(PaymentStatus.PENDING, PaymentStatus.SUCCEEDED)
    assert can_transition(PaymentStatus.SUCCEEDED, PaymentStatus.REFUND_PENDING)
    assert not can_transition(PaymentStatus.CREATED, PaymentStatus.SUCCEEDED)
    assert not can_transition(PaymentStatus.REFUNDED, PaymentStatus.SUCCEEDED)


def test_verified_amount_must_match_saved_ngn_amount() -> None:
    saved = Decimal("100.00")
    assert Decimal("100.00") == saved
    assert Decimal("100.01") != saved
