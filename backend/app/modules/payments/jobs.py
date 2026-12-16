"""Outbox records. Add to the same transaction as the state change."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.modules.payments.models import DurableJob, PaymentOrder


def refresh_job(user_id: UUID, order_id: UUID | None = None) -> DurableJob:
    payload = {"user_id": str(user_id)}
    if order_id:
        payload["order_id"] = str(order_id)
    return DurableJob(
        job_type="INTELLIGENCE_TWIN_REFRESH",
        deduplication_key=f"{user_id}:{uuid4().hex}",
        payload=payload,
        status="PENDING",
        available_at=datetime.now(UTC),
    )


def verify_job(order: PaymentOrder, key: str, delay: int = 0) -> DurableJob:
    return DurableJob(
        job_type="PAYMENT_VERIFY",
        deduplication_key=f"{order.id}:{key}",
        payload={"user_id": str(order.user_id), "order_id": str(order.id)},
        status="PENDING",
        available_at=datetime.now(UTC) + timedelta(seconds=delay),
    )
