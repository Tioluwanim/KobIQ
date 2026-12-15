"""Payment state and transition rules."""

from enum import StrEnum


class PaymentStatus(StrEnum):
    CREATED = "CREATED"
    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
    REVERSED = "REVERSED"
    REFUND_PENDING = "REFUND_PENDING"
    REFUNDED = "REFUNDED"


_ALLOWED = {
    PaymentStatus.CREATED: {
        PaymentStatus.PENDING,
        PaymentStatus.FAILED,
        PaymentStatus.UNKNOWN,
    },
    PaymentStatus.PENDING: {
        PaymentStatus.SUCCEEDED,
        PaymentStatus.FAILED,
        PaymentStatus.UNKNOWN,
        PaymentStatus.REVERSED,
    },
    PaymentStatus.SUCCEEDED: {PaymentStatus.REFUND_PENDING, PaymentStatus.REVERSED},
    PaymentStatus.FAILED: {PaymentStatus.PENDING, PaymentStatus.UNKNOWN, PaymentStatus.SUCCEEDED},
    PaymentStatus.UNKNOWN: {
        PaymentStatus.PENDING,
        PaymentStatus.SUCCEEDED,
        PaymentStatus.FAILED,
        PaymentStatus.REVERSED,
    },
    PaymentStatus.REVERSED: set(),
    PaymentStatus.REFUND_PENDING: {PaymentStatus.REFUND_PENDING, PaymentStatus.REFUNDED},
    PaymentStatus.REFUNDED: set(),
}


def can_transition(current: PaymentStatus, new: PaymentStatus) -> bool:
    return new in _ALLOWED.get(current, set())
